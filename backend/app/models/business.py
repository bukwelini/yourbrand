from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.business_contact import BusinessContact
    from app.models.business_image import BusinessImage
    from app.models.business_service import BusinessService
    from app.models.analytics_event import AnalyticsEvent
    from app.models.category import Category
    from app.models.product import Product
    from app.models.user import User

from app.models.category import business_categories


class Business(Base):
    __tablename__ = "businesses"
    __table_args__ = (
        CheckConstraint(
            "verification_status IN ('pending', 'approved', 'rejected')",
            name="verification_status_values",
        ),
        Index("ix_businesses_name", "name"),
        Index("ix_businesses_owner_id", "owner_id"),
        Index("ix_businesses_category_id", "category_id"),
        Index("ix_businesses_location", "location"),
        Index("ix_businesses_state_city", "state", "city"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    state: Mapped[str | None] = mapped_column(String(64))
    city: Mapped[str | None] = mapped_column(String(128))
    location: Mapped[str | None] = mapped_column(String(255))
    address: Mapped[str | None] = mapped_column(Text)
    website_url: Mapped[str | None] = mapped_column(String(2048))
    is_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    verification_status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="pending",
        server_default="pending",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    owner: Mapped["User"] = relationship(back_populates="businesses")
    category: Mapped["Category"] = relationship(back_populates="businesses")
    categories: Mapped[list["Category"]] = relationship(
        secondary=business_categories,
        back_populates="assigned_businesses",
        overlaps="businesses,category",
    )
    products: Mapped[list["Product"]] = relationship(
        back_populates="business",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    services: Mapped[list["BusinessService"]] = relationship(
        back_populates="business",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    contacts: Mapped[list["BusinessContact"]] = relationship(
        back_populates="business",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    images: Mapped[list["BusinessImage"]] = relationship(
        back_populates="business",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    analytics_events: Mapped[list["AnalyticsEvent"]] = relationship(
        back_populates="business",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    @property
    def category_ids(self) -> list[int]:
        assigned_ids = [category.id for category in self.categories]
        return assigned_ids or [self.category_id]
