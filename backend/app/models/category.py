from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    Table,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

business_categories = Table(
    "business_categories",
    Base.metadata,
    Column(
        "business_id",
        ForeignKey("businesses.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "category_id",
        ForeignKey("categories.id", ondelete="RESTRICT"),
        primary_key=True,
    ),
    Index("ix_business_categories_category_id", "category_id"),
)

if TYPE_CHECKING:
    from app.models.business import Business
    from app.models.product import Product


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (
        Index("ix_categories_parent_id", "parent_id"),
        Index("ix_categories_is_active", "is_active"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT")
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    businesses: Mapped[list["Business"]] = relationship(
        back_populates="category",
        passive_deletes="all",
    )
    parent: Mapped["Category | None"] = relationship(
        back_populates="children",
        remote_side="Category.id",
    )
    children: Mapped[list["Category"]] = relationship(
        back_populates="parent",
        passive_deletes="all",
    )
    assigned_businesses: Mapped[list["Business"]] = relationship(
        secondary=business_categories,
        back_populates="categories",
        overlaps="businesses,category",
    )
    products: Mapped[list["Product"]] = relationship(
        back_populates="category",
        passive_deletes="all",
    )
