import jwt
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.core.config import settings
from app.core.security import get_password_hash, verify_password
from app.modules.users.schemas import ChangePasswordSchema, UserCreate, UserLogin
from app.modules.users.services import UserService


def test_password_hashing():
    raw_password = "Password123!"
    hashed = get_password_hash(raw_password)

    assert hashed != raw_password
    assert verify_password(raw_password, hashed) is True
    assert verify_password("WrongPassword!", hashed) is False


@pytest.mark.asyncio
async def test_service_register_user(db_session):
    service = UserService(db_session)
    user_in = UserCreate(name="Nik", email="nik@example.com", password="Password123!")

    user = await service.register(user_in)

    assert user.id is not None
    assert user.email == "nik@example.com"
    assert user.name == "Nik"
    assert user.token_version == 0
    assert verify_password("Password123!", user.password) is True


@pytest.mark.asyncio
async def test_service_get_user_by_email_and_name(db_session):
    service = UserService(db_session)
    user_in = UserCreate(name="Alex", email="alex@example.com", password="Password123!")
    await service.register(user_in)

    found_by_email = await service.get_user_by_email("alex@example.com")
    found_by_name = await service.get_user_by_name("Alex")
    not_found = await service.get_user_by_email("nobody@example.com")

    assert found_by_email is not None
    assert found_by_name is not None
    assert found_by_email.id == found_by_name.id
    assert not_found is None


@pytest.mark.asyncio
async def test_service_login_token_payload_has_ver_and_no_email(db_session):
    service = UserService(db_session)
    user_in = UserCreate(name="PayloadUser", email="payload@example.com", password="Password123!")
    user = await service.register(user_in)
    user.is_active = True
    await db_session.commit()

    token = await service.login(UserLogin(email="payload@example.com", password="Password123!"))
    decoded = jwt.decode(
        token.access_token,
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM],
    )
    assert decoded["sub"] == str(user.id)
    assert decoded["ver"] == 0
    assert "email" not in decoded


@pytest.mark.asyncio
async def test_service_login_wrong_password(db_session):
    service = UserService(db_session)
    user_in = UserCreate(
        name="WrongPassUser",
        email="wrongpass@example.com",
        password="Password123!",
    )
    user = await service.register(user_in)
    user.is_active = True
    await db_session.commit()

    with pytest.raises(HTTPException) as exc_info:
        await service.login(
            UserLogin(email="wrongpass@example.com", password="WrongPassword123!")
        )
    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_service_logout_increments_version_and_revokes_refresh(db_session):
    service = UserService(db_session)
    user_in = UserCreate(
        name="SvcLogoutUser",
        email="svc_logout@example.com",
        password="Password123!",
    )
    user = await service.register(user_in)
    user.is_active = True
    await db_session.commit()

    tokens = await service.login(
        UserLogin(email="svc_logout@example.com", password="Password123!")
    )
    await service.logout(user)
    assert user.token_version == 1

    with pytest.raises(HTTPException) as exc_info:
        await service.refresh_tokens(tokens.refresh_token)
    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_service_change_password_success_and_revokes_refresh(db_session):
    service = UserService(db_session)
    user_in = UserCreate(
        name="ChangePassUser",
        email="changepass@example.com",
        password="OldPassword123!",
    )
    user = await service.register(user_in)
    user.is_active = True
    await db_session.commit()

    old_tokens = await service.login(
        UserLogin(email="changepass@example.com", password="OldPassword123!")
    )

    change_schema = ChangePasswordSchema(
        old_password="OldPassword123!",
        new_password="NewPassword123!",
        confirm_password="NewPassword123!",
    )
    await service.change_password(user, change_schema)
    assert user.token_version == 1

    with pytest.raises(HTTPException) as exc_info:
        await service.refresh_tokens(old_tokens.refresh_token)
    assert exc_info.value.status_code == 401

    new_tokens = await service.login(
        UserLogin(email="changepass@example.com", password="NewPassword123!")
    )
    assert new_tokens.access_token is not None


@pytest.mark.asyncio
async def test_service_change_password_same_password():
    with pytest.raises(ValidationError):
        ChangePasswordSchema(
            old_password="Password123!",
            new_password="Password123!",
            confirm_password="Password123!",
        )