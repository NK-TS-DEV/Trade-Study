import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_user_success(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "UniqueSuccessUser",
            "email": "unique_success@example.com",
            "password": "Password123!",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "unique_success@example.com"


@pytest.mark.asyncio
async def test_register_user_weak_password(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "TestUser2",
            "email": "test2@example.com",
            "password": "Password123",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    user_data = {
        "name": "TestUser3",
        "email": "duplicate@example.com",
        "password": "Password123!",
    }
    first = await client.post("/api/v1/auth/register", json=user_data)
    assert first.status_code == 201

    second = await client.post("/api/v1/auth/register", json=user_data)
    assert second.status_code in (400, 409)
