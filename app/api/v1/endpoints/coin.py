from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_async_session
from app.modules.coins.schemas import CoinMarketItem
from app.modules.coins.services import CoinService

router = APIRouter(dependencies=[Depends(get_current_user)])


def get_coin_service(session: AsyncSession = Depends(get_async_session)) -> CoinService:
    return CoinService(session=session)


@router.get("", response_model=list[CoinMarketItem])
async def list_coins(
    limit: int = Query(100, ge=1, le=100),
    service: CoinService = Depends(get_coin_service),
):
    return await service.list_coins(limit=limit)


@router.get("/{symbol}", response_model=CoinMarketItem)
async def get_coin_by_symbol(
    symbol: str,
    service: CoinService = Depends(get_coin_service),
):
    db_coin = await service.get_db_coin(symbol)
    if db_coin is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Coin '{symbol.upper()}' not found",
        )
    return db_coin
