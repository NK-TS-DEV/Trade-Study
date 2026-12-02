from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col

from app.modules.coins.CoinMarketApp_api import CoinMarketClient
from app.modules.coins.models import Coin


def _to_decimal(val) -> Decimal | None:
    if val is None:
        return None
    return Decimal(str(val))


def _format_coin(coin_obj: dict, symbol: str, convert: str = "USD") -> dict:
    quote = (coin_obj.get("quote") or {}).get(convert, {})
    return {
        "cmc_id": coin_obj.get("id"),
        "symbol": symbol,
        "name": coin_obj.get("name", symbol),
        "price": quote.get("price"),
        "percent_change_24h": quote.get("percent_change_24h"),
        "volume_24h": quote.get("volume_24h"),
        "market_cap": quote.get("market_cap"),
        "source": "coinmarketcap",
        "updated_at": datetime.now(UTC),
    }


class CoinService:
    def __init__(
        self,
        market_client: CoinMarketClient | None = None,
        session: AsyncSession | None = None,
    ):
        self.market_client = market_client
        self.session = session

    def get_top_coins(self, limit: int = 100, convert: str = "USD") -> list[dict]:
        if self.market_client is None:
            raise RuntimeError("Database session is required")

        raw_items = self.market_client.get_listings(limit=limit, convert=convert)
        result = []

        for coin_obj in raw_items:
            symbol = (coin_obj.get("symbol") or "").upper()
            if not symbol:
                continue
            result.append(_format_coin(coin_obj=coin_obj, symbol=symbol, convert=convert))

        return result

    async def upsert_coin(self, record: dict) -> Coin:
        if self.session is None:
            raise RuntimeError("Database session is required")

        symbol = record["symbol"].upper()
        stmt = select(Coin).where(col(Coin.symbol) == symbol)
        coin = (await self.session.execute(stmt)).scalar_one_or_none()

        now = record.get("updated_at") or datetime.now(UTC)
        price = _to_decimal(record.get("price"))
        if price is None:
            price = Decimal("0")
        volume_24h = _to_decimal(record.get("volume_24h"))
        market_cap = _to_decimal(record.get("market_cap"))

        if coin is None:
            coin = Coin(
                cmc_id=record.get("cmc_id"),
                symbol=symbol,
                name=record.get("name", symbol),
                price=price,
                percent_change_24h=record.get("percent_change_24h"),
                volume_24h=volume_24h,
                market_cap=market_cap,
                source=record.get("source", "coinmarketcap"),
                updated_at=now,
            )
            self.session.add(coin)
        else:
            if record.get("cmc_id") is not None:
                coin.cmc_id = record["cmc_id"]
            if record.get("name"):
                coin.name = record["name"]
            coin.price = price
            coin.percent_change_24h = record.get("percent_change_24h")
            coin.volume_24h = volume_24h
            coin.market_cap = market_cap
            coin.source = record.get("source", coin.source)
            coin.updated_at = now

        await self.session.commit()
        await self.session.refresh(coin)
        return coin

    async def sync_top_coins(self, limit: int = 100, convert: str = "USD") -> int:
        items = self.get_top_coins(limit=limit, convert=convert)
        count = 0
        for record in items:
            if record.get("price") is None:
                continue
            await self.upsert_coin(record)
            count += 1
        return count

    async def get_db_coin(self, symbol: str) -> Coin | None:
        if self.session is None:
            return None
        stmt = select(Coin).where(col(Coin.symbol) == symbol.strip().upper())
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list_coins(self, limit: int = 100) -> list[Coin]:
        if self.session is None:
            raise RuntimeError("Database session is required")

        safe_limit = max(1, min(limit, 100))
        stmt = (
            select(Coin)
            .order_by(col(Coin.market_cap).desc().nullslast(), col(Coin.id).asc())
            .limit(safe_limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
