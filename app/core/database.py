from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlmodel import SQLModel
from app.modules.users.models import User

# 1. Асинхронний URL (для SQLite обов'язково sqlite+aiosqlite)
# Якщо буде Postgres: "postgresql+asyncpg://postgres:postgres@localhost:5432/trade_study"
DATABASE_URL = "sqlite+aiosqlite:///./database.db"

# 2. Створюємо асинхронний двигун
engine = create_async_engine(
    DATABASE_URL, 
    echo=True, # Логування SQL у консоль
    future=True
)

# 3. Фабрика асинхронних сесій
async_session_maker = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

# 4. Функція для створення таблиць при запуску (замість міграцій на старті)
async def init_db():
    async with engine.begin() as conn:
        # SQLModel знає про всі створені моделі і створить таблиці в БД
        await conn.run_sync(SQLModel.metadata.create_all)

# 5. Dependency (залежність) для отримання сесії в FastAPI ендпоінтах
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session