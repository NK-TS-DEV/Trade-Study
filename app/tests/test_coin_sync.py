from decimal import Decimal
from typing import cast

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.coins.CoinMarketApp_api import CoinMarketClient
from app.modules.coins.models import Coin
from app.modules.coins.repository import CoinRepository
from app.modules.coins.services import CoinSyncService


class FakeCMC:
    """Stands in for CoinMarketClient: returns a prepared listing, no network."""

    def __init__(self, listings: list[dict]) -> None:
        self.listings = listings

    def get_listings(self, limit: int = 100, convert: str = "USD") -> list[dict]:
        return self.listings[:limit]


def cmc_item(cmc_id: int | None, symbol: str, price, market_cap: int = 1000) -> dict:
    """Builds one coin in the same shape CoinMarketCap returns."""
    return {
        "id": cmc_id,
        "symbol": symbol,
        "name": symbol,
        "quote": {
            "USD": {
                "price": price,
                "market_cap": market_cap,
                "volume_24h": 1,
                "percent_change_24h": 0,
            }
        },
    }


def make_service(session: AsyncSession, listings: list[dict]) -> CoinSyncService:
    client = cast(CoinMarketClient, FakeCMC(listings))
    return CoinSyncService(client=client, repo=CoinRepository(session))


async def count_coins(session: AsyncSession) -> int:
    result = await session.execute(select(func.count()).select_from(Coin))
    return result.scalar_one()


async def price_of(session: AsyncSession, cmc_id: int) -> Decimal:
    result = await session.execute(select(Coin.price).where(Coin.cmc_id == cmc_id))
    return result.scalar_one()


@pytest.mark.asyncio
async def test_two_syncs_keep_row_count_and_update_prices(db_session):
    first = make_service(db_session, [cmc_item(1, "BTC", 100), cmc_item(1027, "ETH", 10)])
    assert await first.sync_top() == 2
    assert await count_coins(db_session) == 2

    second = make_service(db_session, [cmc_item(1, "BTC", 200), cmc_item(1027, "ETH", 20)])
    assert await second.sync_top() == 2

    assert await count_coins(db_session) == 2
    assert await price_of(db_session, 1) == Decimal("200")
    assert await price_of(db_session, 1027) == Decimal("20")


@pytest.mark.asyncio
async def test_sync_skips_coin_without_price(db_session):
    service = make_service(db_session, [cmc_item(1, "BTC", 100), cmc_item(2, "XXX", None)])

    assert await service.sync_top() == 1
    assert await count_coins(db_session) == 1


@pytest.mark.asyncio
async def test_sync_skips_coin_without_id(db_session):
    service = make_service(db_session, [cmc_item(None, "BAD", 5), cmc_item(1, "BTC", 100)])

    assert await service.sync_top() == 1
    assert await count_coins(db_session) == 1


@pytest.mark.asyncio
async def test_sync_dedupes_same_cmc_id_in_one_batch(db_session):
    service = make_service(db_session, [cmc_item(1, "BTC", 100), cmc_item(1, "BTC", 150)])

    assert await service.sync_top() == 1
    assert await count_coins(db_session) == 1
    assert await price_of(db_session, 1) == Decimal("150")


@pytest.mark.asyncio
async def test_sync_keeps_two_coins_with_same_symbol(db_session, client, auth_headers):
    service = make_service(
        db_session,
        [cmc_item(825, "USDT", 1, market_cap=1000), cmc_item(99999, "USDT", 1, market_cap=5)],
    )

    assert await service.sync_top() == 2
    assert await count_coins(db_session) == 2

    response = await client.get("/api/v1/coins/usdt", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["cmc_id"] == 825


@pytest.mark.asyncio
async def test_sync_handles_listing_above_asyncpg_param_limit(db_session):
    total = 5000  # 5000 × 9 колонок = 45000 параметров, лимит asyncpg 32767
    listings = [cmc_item(i, f"C{i}", 1, market_cap=i) for i in range(1, total + 1)]
    service = make_service(db_session, listings)

    assert await service.sync_top(limit=total) == total
    assert await count_coins(db_session) == total
