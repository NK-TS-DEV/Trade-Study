from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col

from app.modules.coins.models import Coin


def _to_decimal(val) -> Decimal | None:
    if val is None:
        return None
    return Decimal(str(val))


class CoinRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_top(self, limit: int) -> list[Coin]:
        stmt = (
            select(Coin)
            .order_by(col(Coin.market_cap).desc().nullslast(), col(Coin.id).asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_symbol(self, symbol: str) -> Coin | None:
        stmt = select(Coin).where(col(Coin.symbol) == symbol.strip().upper())
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def upsert_coin(self, record: dict) -> Coin:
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
