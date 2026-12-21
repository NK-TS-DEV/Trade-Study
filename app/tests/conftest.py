import os

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import pool
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.modules.coins.models  # noqa: F401
import app.modules.users.models  # noqa: F401
from app.core.config import settings
from app.core.database import Base, get_async_session
from app.core.security import create_email_verification_token
from app.main import app as fastapi_app


def _build_test_database_url() -> URL:
    explicit = os.getenv("TEST_DATABASE_URL")
    if explicit:
        url = make_url(explicit)
    else:
        dev_url = make_url(settings.DATABASE_URL)
        url = dev_url.set(database=f"{dev_url.database}_test")

    if "test" not in (url.database or ""):
        raise RuntimeError(
            f"Tests run only on a database with 'test' in its name, got: {url.database!r}"
        )
    return url


TEST_DATABASE_URL = _build_test_database_url()


@pytest_asyncio.fixture(scope="function")
async def db_session():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=pool.NullPool)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession):
    async def _override_get_session():
        yield db_session

    fastapi_app.dependency_overrides[get_async_session] = _override_get_session

    async with AsyncClient(transport=ASGITransport(app=fastapi_app), base_url="http://test") as ac:
        yield ac

    fastapi_app.dependency_overrides.clear()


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
