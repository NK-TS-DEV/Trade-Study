import asyncio

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.database import DATABASE_URL
from app.modules.coins.celery_app import celery_app
from app.modules.coins.CoinMarketApp_api import CoinMarketClient
from app.modules.coins.repository import CoinRepository
from app.modules.coins.services import CoinSyncService


async def _run_sync(limit: int, convert: str) -> int:
    engine = create_async_engine(DATABASE_URL, future=True)
    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    client = CoinMarketClient(api_key=settings.COIN_MARKET_CAP)
    try:
        async with session_maker() as session:
            repo = CoinRepository(session=session)
            service = CoinSyncService(client=client, repo=repo)
            return await service.sync_top(limit=limit, convert=convert)
    finally:
        client.close()
        await engine.dispose()


@celery_app.task(name="app.modules.coins.tasks.sync_top_coins_task")
def sync_top_coins_task(limit: int = 100, convert: str = "USD") -> int:
    return asyncio.run(_run_sync(limit=limit, convert=convert))
