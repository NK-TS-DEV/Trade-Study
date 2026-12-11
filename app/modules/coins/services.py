from datetime import UTC, datetime

from app.modules.coins.CoinMarketApp_api import CoinMarketClient
from app.modules.coins.repository import CoinRepository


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


class CoinSyncService:
    def __init__(self, client: CoinMarketClient, repo: CoinRepository) -> None:
        self.client = client
        self.repo = repo

    def get_top_coins(self, limit: int = 100, convert: str = "USD") -> list[dict]:
        raw_items = self.client.get_listings(limit=limit, convert=convert)
        result = []

        for coin_obj in raw_items:
            symbol = (coin_obj.get("symbol") or "").upper()
            if not symbol:
                continue
            result.append(_format_coin(coin_obj=coin_obj, symbol=symbol, convert=convert))

        return result

    async def sync_top(self, limit: int = 100, convert: str = "USD") -> int:
        items = self.get_top_coins(limit=limit, convert=convert)
        count = 0
        for record in items:
            if record.get("price") is None:
                continue
            await self.repo.upsert_coin(record)
            count += 1
        return count
