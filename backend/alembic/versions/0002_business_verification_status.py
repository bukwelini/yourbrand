"""Add a business verification status.

Revision ID: 0002_business_verify_status
Revises: 0001_core_tables
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_business_verify_status"
down_revision: Union[str, None] = "0001_core_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "businesses",
        sa.Column(
            "verification_status",
            sa.String(length=16),
            server_default="pending",
            nullable=False,
        ),
    )
    op.execute(
        "UPDATE businesses SET verification_status = 'approved' "
        "WHERE is_verified = true"
    )
    op.create_check_constraint(
        op.f("ck_businesses_verification_status_values"),
        "businesses",
        "verification_status IN ('pending', 'approved', 'rejected')",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_businesses_verification_status_values"),
        "businesses",
        type_="check",
    )
    op.drop_column("businesses", "verification_status")
