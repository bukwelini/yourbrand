"""Add structured Nigerian state and city fields to businesses.

Revision ID: 0005_business_nigeria_locations
Revises: 0004_marketplace_products
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005_business_nigeria_locations"
down_revision: Union[str, None] = "0004_marketplace_products"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "businesses",
        sa.Column("state", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "businesses",
        sa.Column("city", sa.String(length=128), nullable=True),
    )
    op.create_index(
        "ix_businesses_state_city",
        "businesses",
        ["state", "city"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_businesses_state_city", table_name="businesses")
    op.drop_column("businesses", "city")
    op.drop_column("businesses", "state")
