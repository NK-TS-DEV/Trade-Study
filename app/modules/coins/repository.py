from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.coins.models import Coin

MAX_QUERY_PARAMS = 32767

_UPSERT_COLUMNS = (
    "symbol",
    "name",
    "price",
    "percent_change_24h",
    "volume_24h",
    "market_cap",
    "updated_at",
)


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

        batch_size = MAX_QUERY_PARAMS // len(rows[0])

        for start in range(0, len(rows), batch_size):
            batch = rows[start : start + batch_size]
            stmt = insert(Coin).values(batch)
            stmt = stmt.on_conflict_do_update(
                index_elements=[Coin.cmc_id],
                set_={col: stmt.excluded[col] for col in _UPSERT_COLUMNS},
            )
            await self.session.execute(stmt)

        await self.session.commit()
        return len(rows)
