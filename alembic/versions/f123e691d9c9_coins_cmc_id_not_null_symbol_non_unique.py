"""coins: cmc_id not null, symbol non-unique

Revision ID: f123e691d9c9
Revises: 4ae771758f2f
Create Date: 2026-12-18 14:32:16.921303

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f123e691d9c9'
down_revision: Union[str, Sequence[str], None] = '4ae771758f2f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # coins is a CoinMarketCap cache: the next sync run restores every row.
    # Rows without cmc_id cannot be backfilled (no network in migrations),
    # and they would make SET NOT NULL fail, so drop them first.
    op.execute("DELETE FROM coins WHERE cmc_id IS NULL")

    op.alter_column('coins', 'cmc_id',
               existing_type=sa.INTEGER(),
               nullable=False)

    # symbol is not a stable key on CMC (many tokens share a ticker):
    # keep the index for fast lookups, but drop the unique constraint.
    op.drop_index(op.f('ix_coins_symbol'), table_name='coins')
    op.create_index(op.f('ix_coins_symbol'), 'coins', ['symbol'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_coins_symbol'), table_name='coins')
    # NOTE: this fails if duplicate symbols appeared after the upgrade
    # (different tokens with the same ticker). That is an honest limit of
    # this downgrade: remove the duplicates manually before running it.
    # Rows deleted in upgrade() are not restored; the next sync refills them.
    op.create_index(op.f('ix_coins_symbol'), 'coins', ['symbol'], unique=True)
    op.alter_column('coins', 'cmc_id',
               existing_type=sa.INTEGER(),
               nullable=True)