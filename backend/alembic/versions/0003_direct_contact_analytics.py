"""Persist business profile views and contact clicks.

Revision ID: 0003_direct_contact_analytics
Revises: 0002_business_verify_status
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_direct_contact_analytics"
down_revision: Union[str, None] = "0002_business_verify_status"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "analytics_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("business_id", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(length=32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "event_type IN ('profile_view', 'whatsapp', 'phone', 'email', 'website')",
            name=op.f("ck_analytics_events_event_type_values"),
        ),
        sa.ForeignKeyConstraint(
            ["business_id"],
            ["businesses.id"],
            name=op.f("fk_analytics_events_business_id_businesses"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analytics_events")),
    )
    op.create_index(
        "ix_analytics_events_business_id",
        "analytics_events",
        ["business_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_analytics_events_business_id", table_name="analytics_events")
    op.drop_table("analytics_events")
