from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.coins.models import Coin


def _to_decimal(val) -> Decimal | None:
    if val is None:
        return None
    return Decimal(str(val))


class CoinRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_top(self, limit: int) -> list[Coin]:
        stmt = select(Coin).order_by(Coin.market_cap.desc().nullslast(), Coin.id.asc()).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_symbol(self, symbol: str) -> Coin | None:
        stmt = (
            select(Coin)
            .where(Coin.symbol == symbol.strip().upper())
            .order_by(Coin.market_cap.desc().nullslast(), Coin.id.asc())
            .limit(1)
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def upsert_many(self, rows: list[dict]) -> int:
        if not rows:
            return 0
        stmt = insert(Coin).values(rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=[Coin.cmc_id],
            set_={
                "price": stmt.excluded.price,
                "symbol": stmt.excluded.symbol,
                "name": stmt.excluded.name,
                "percent_change_24h": stmt.excluded.percent_change_24h,
                "volume_24h": stmt.excluded.volume_24h,
                "market_cap": stmt.excluded.market_cap,
                "updated_at": stmt.excluded.updated_at,
            },
        )
        await self.session.execute(stmt)
        await self.session.commit()
        return len(rows)
