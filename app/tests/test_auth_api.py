import pytest
from httpx import AsyncClient

from app.core.security import create_email_verification_token


async def _register_verify_and_login(
    client: AsyncClient,
    *,
    name: str,
    email: str,
    password: str = "Password123!",
) -> dict[str, str]:
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert reg_res.status_code == 201

    verify_token = create_email_verification_token(email)
    verify_res = await client.get(f"/api/v1/auth/verify-email?token={verify_token}")
    assert verify_res.status_code == 200

    login_res = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert login_res.status_code == 200
    tokens = login_res.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens
    assert tokens["token_type"] == "bearer"
    return tokens


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    await _register_verify_and_login(
        client,
        name="AuthUser",
        email="auth@example.com",
    )


@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "wrong@example.com", "password": "WrongPassword123!"},
    )
    assert response.status_code in (400, 401)


@pytest.mark.asyncio
async def test_refresh_token_success(client: AsyncClient):
    tokens = await _register_verify_and_login(
        client,
        name="RefreshUser",
        email="refresh@example.com",
    )

    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_get_me_unauthorized(client: AsyncClient):
    response = await client.get("/api/v1/users/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_logout_revokes_access_and_refresh_tokens(client: AsyncClient):
    tokens = await _register_verify_and_login(
        client,
        name="LogoutUser",
        email="logout@example.com",
    )
    old_headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    old_refresh = tokens["refresh_token"]

    # До logout токен работает
    me_before = await client.get("/api/v1/users/me", headers=old_headers)
    assert me_before.status_code == 200

    # Делаем logout
    logout_res = await client.post("/api/v1/auth/logout", headers=old_headers)
    assert logout_res.status_code == 200

    # Старый access после logout -> 401
    me_after = await client.get("/api/v1/users/me", headers=old_headers)
    assert me_after.status_code == 401

    # Старый refresh после logout -> 401
    refresh_after = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh},
    )
    assert refresh_after.status_code == 401


@pytest.mark.asyncio
async def test_change_password_revokes_old_access_and_refresh_tokens(client: AsyncClient):
    old_password = "OldPassword123!"
    new_password = "NewPassword123!"
    tokens = await _register_verify_and_login(
        client,
        name="ChangePassApiUser",
        email="changepass_api@example.com",
        password=old_password,
    )
    old_headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    old_refresh = tokens["refresh_token"]

    change_res = await client.post(
        "/api/v1/auth/change-password",
        headers=old_headers,
        json={
            "old_password": old_password,
            "new_password": new_password,
            "confirm_password": new_password,
        },
    )
    assert change_res.status_code == 200

    # Старый access после смены пароля -> 401
    me_old = await client.get("/api/v1/users/me", headers=old_headers)
    assert me_old.status_code == 401

    # Старый refresh после смены пароля -> 401
    refresh_old = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh},
    )
    assert refresh_old.status_code == 401

    # Новый пароль позволяет залогиниться и получить свежие токены
    new_login = await client.post(
        "/api/v1/auth/login",
        data={"username": "changepass_api@example.com", "password": new_password},
    )
    assert new_login.status_code == 200
    new_headers = {"Authorization": f"Bearer {new_login.json()['access_token']}"}
    me_new = await client.get("/api/v1/users/me", headers=new_headers)
    assert me_new.status_code == 200
