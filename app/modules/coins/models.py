from datetime import UTC, datetime
from decimal import Decimal

from sqlmodel import Field, SQLModel


class Coin(SQLModel, table=True):  # type: ignore[call-arg]
    __tablename__ = "coins"

    id: int | None = Field(default=None, primary_key=True)
    cmc_id: int | None = Field(default=None, unique=True)
    symbol: str = Field(max_length=20, unique=True, index=True)
    name: str = Field(max_length=100)

    price: Decimal = Field(max_digits=20, decimal_places=8)
    percent_change_24h: float | None = Field(default=None)
    volume_24h: Decimal | None = Field(default=None, max_digits=24, decimal_places=2)
    market_cap: Decimal | None = Field(default=None, max_digits=24, decimal_places=2)

    source: str = Field(default="coinmarketcap", max_length=50)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
