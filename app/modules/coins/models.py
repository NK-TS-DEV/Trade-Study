from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Coin(Base):
    __tablename__ = "coins"

    id: Mapped[int] = mapped_column(primary_key=True)
    cmc_id: Mapped[int | None] = mapped_column(unique=True, nullable=True)
    symbol: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))

    price: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    percent_change_24h: Mapped[float | None] = mapped_column(nullable=True)
    volume_24h: Mapped[Decimal | None] = mapped_column(Numeric(24, 2), nullable=True)
    market_cap: Mapped[Decimal | None] = mapped_column(Numeric(24, 2), nullable=True)

    source: Mapped[str] = mapped_column(String(50), default="coinmarketcap")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )
