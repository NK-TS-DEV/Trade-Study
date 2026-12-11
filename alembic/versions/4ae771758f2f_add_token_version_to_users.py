"""add token_version to users

Revision ID: 4ae771758f2f
Revises: 62a46602d59c
Create Date: 2026-12-09 15:11:09.844971

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4ae771758f2f'
down_revision: Union[str, Sequence[str], None] = '62a46602d59c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("users", "token_version")