from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_async_session
from app.modules.coins.CoinMarketApp_api import CoinMarketClient
from app.modules.coins.schemas import CoinMarketItem
from app.modules.coins.services import CoinService

router = APIRouter(dependencies=[Depends(get_current_user)])


def get_coin_service(session: AsyncSession = Depends(get_async_session)) -> CoinService:
    client = CoinMarketClient(api_key=settings.COIN_MARKET_CAP)
    return CoinService(market_client=client, session=session)


@router.get("/top", response_model=list[CoinMarketItem])
def get_top_coins(
    limit: int = 100,
    convert: str = "USD",
    service: CoinService = Depends(get_coin_service),
):
    try:
        return service.get_top_coins(limit=limit, convert=convert)
    finally:
        service.market_client.close()


@router.get("/{symbol}", response_model=CoinMarketItem)
async def get_coin_by_symbol(
    symbol: str,
    convert: str = "USD",
    service: CoinService = Depends(get_coin_service),
):
    try:
        if convert.upper() == "USD":
            db_coin = await service.get_db_coin(symbol)
            if db_coin is not None:
                return db_coin

        coin_data = service.get_coin_by_symbol(symbol=symbol, convert=convert)
        if coin_data is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Coin '{symbol.upper()}' not found",
            )
        return coin_data
    finally:
        service.market_client.close()
