from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class CoinMarketItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    cmc_id: int | None = None
    symbol: str
    name: str
    price: Decimal | float | None = None
    percent_change_24h: float | None = None
    volume_24h: Decimal | float | None = None
    market_cap: Decimal | float | None = None
    source: str = "coinmarketcap"
    updated_at: datetime


class CoinSymbol(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    symbol: str
    name: str
    price: Decimal | float | None = None
    updated_at: datetime
