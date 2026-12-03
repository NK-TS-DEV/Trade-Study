from datetime import UTC, datetime
from decimal import Decimal

import pytest
import pytest_asyncio

from app.core.security import create_email_verification_token
from app.modules.coins.models import Coin


def make_coin(cmc_id: int, symbol: str, market_cap: Decimal | None) -> Coin:
    return Coin(
        cmc_id=cmc_id,
        symbol=symbol,
        name=f"{symbol} coin",
        price=Decimal("1"),
        percent_change_24h=0.0,
        volume_24h=Decimal("1000"),
        market_cap=market_cap,
        source="coinmarketcap",
        updated_at=datetime.now(UTC),
    )


@pytest_asyncio.fixture
async def auth_headers(client):
    email = "coins@example.com"
    password = "Password123!"

    await client.post(
        "/api/v1/auth/register",
        json={"name": "CoinsUser", "email": email, "password": password},
    )
    verify_token = create_email_verification_token(email)
    await client.get(f"/api/v1/auth/verify-email?token={verify_token}")

    login = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest_asyncio.fixture
async def seeded_coins(db_session):
    # Монети кладемо напряму через сесію: CMC для цих тестів не потрібен.
    db_session.add_all(
        [
            make_coin(1, "BTC", Decimal("1000")),
            make_coin(2, "ETH", Decimal("500")),
            make_coin(3, "XRP", Decimal("100")),
            make_coin(4, "DOGE", None),
        ]
    )
    await db_session.commit()


@pytest.mark.asyncio
async def test_list_coins_sorted_by_market_cap(client, auth_headers, seeded_coins):
    response = await client.get("/api/v1/coins", headers=auth_headers)

    assert response.status_code == 200
    symbols = [coin["symbol"] for coin in response.json()]
    # За market_cap за спаданням, монета без market_cap — в кінці
    assert symbols == ["BTC", "ETH", "XRP", "DOGE"]


@pytest.mark.asyncio
async def test_list_coins_respects_limit(client, auth_headers, seeded_coins):
    response = await client.get("/api/v1/coins", params={"limit": 2}, headers=auth_headers)

    assert response.status_code == 200
    symbols = [coin["symbol"] for coin in response.json()]
    assert symbols == ["BTC", "ETH"]


@pytest.mark.asyncio
@pytest.mark.parametrize("limit", [0, 101])
async def test_list_coins_limit_out_of_range(client, auth_headers, limit):
    response = await client.get("/api/v1/coins", params={"limit": limit}, headers=auth_headers)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_coin_not_found(client, auth_headers, seeded_coins):
    response = await client.get("/api/v1/coins/NOPE", headers=auth_headers)

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_coin_by_lowercase_symbol(client, auth_headers, seeded_coins):
    response = await client.get("/api/v1/coins/btc", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["symbol"] == "BTC"


@pytest.mark.asyncio
async def test_coins_require_auth(client, seeded_coins):
    list_response = await client.get("/api/v1/coins")
    detail_response = await client.get("/api/v1/coins/BTC")

    assert list_response.status_code == 401
    assert detail_response.status_code == 401
