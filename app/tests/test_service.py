import pytest

from app.modules.users.schemas import UserCreate
from app.modules.users.services import UserService, get_password_hash, verify_password


def test_password_hashing():
    raw_password = "Password123"
    hashed = get_password_hash(raw_password)

    assert hashed != raw_password
    assert verify_password(raw_password, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


@pytest.mark.asyncio
async def test_service_register_user(db_session):
    service = UserService(db_session)
    user_in = UserCreate(name="Nik", email="nik@example.com", password="Password123!")

    user = await service.register(user_in)

    assert user.id is not None
    assert user.email == "nik@example.com"
    assert user.name == "Nik"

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
    assert found_by_email.id == found_by_name.id
    assert not_found is None
