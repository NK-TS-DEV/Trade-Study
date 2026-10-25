import pytest

from app.core.security import create_email_verification_token


@pytest.mark.asyncio
async def test_login_success(client):
    user_data = {
        "name": "AuthUser",
        "email": "auth@example.com",
        "password": "Password123!",
    }
    await client.post("/api/v1/auth/register", json=user_data)

    verify_token = create_email_verification_token("auth@example.com")
    await client.get(f"/api/v1/auth/verify-email?token={verify_token}")

    login_data = {
        "username": "auth@example.com",
        "password": "Password123!",
    }
    response = await client.post("/api/v1/auth/login", data=login_data)

    if response.status_code == 422:
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "auth@example.com", "password": "Password123!"},
        )

    assert response.status_code == 200
    tokens = response.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens
    assert tokens["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_invalid_credentials(client):
    login_data = {
        "username": "wrong@example.com",
        "password": "WrongPassword123!",
    }
    response = await client.post("/api/v1/auth/login", data=login_data)

    if response.status_code == 422:
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "wrong@example.com", "password": "WrongPassword123!"},
        )

    assert response.status_code in (400, 401)


@pytest.mark.asyncio
async def test_refresh_token_success(client):
    user_data = {
        "name": "RefreshUser",
        "email": "refresh@example.com",
        "password": "Password123!",
    }
    await client.post("/api/v1/auth/register", json=user_data)

    verify_token = create_email_verification_token("refresh@example.com")
    await client.get(f"/api/v1/auth/verify-email?token={verify_token}")

    login_res = await client.post(
        "/api/v1/auth/login",
        data={"username": "refresh@example.com", "password": "Password123!"},
    )
    if login_res.status_code == 422:
        login_res = await client.post(
            "/api/v1/auth/login",
            json={"email": "refresh@example.com", "password": "Password123!"},
        )

    assert login_res.status_code == 200
    refresh_token = login_res.json()["refresh_token"]

    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_get_me_unauthorized(client):
    response = await client.get("/api/v1/users/me")
    assert response.status_code == 401
