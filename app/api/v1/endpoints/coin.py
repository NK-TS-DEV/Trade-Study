from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_async_session
from app.modules.coins.repository import CoinRepository
from app.modules.coins.schemas import CoinMarketItem

router = APIRouter(dependencies=[Depends(get_current_user)])


def get_coin_repo(session: AsyncSession = Depends(get_async_session)) -> CoinRepository:
    return CoinRepository(session=session)


@router.get("", response_model=list[CoinMarketItem])
async def list_coins(
    limit: int = Query(100, ge=1, le=100),
    repo: CoinRepository = Depends(get_coin_repo),
):
    return await repo.list_top(limit=limit)


@router.get("/{symbol}", response_model=CoinMarketItem)
async def get_coin_by_symbol(
    symbol: str,
    repo: CoinRepository = Depends(get_coin_repo),
):
    db_coin = await repo.get_by_symbol(symbol)
    if db_coin is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Coin '{symbol.upper()}' not found",
        )
    return db_coin
