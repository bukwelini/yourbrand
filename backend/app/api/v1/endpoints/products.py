from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.models import Business, Category, Product
from app.schemas.product import ProductResponse

router = APIRouter()


@router.get("", response_model=list[ProductResponse])
def list_products(
    category_id: int | None = Query(default=None, gt=0),
    business_id: int | None = Query(default=None, gt=0),
    q: str | None = Query(default=None, min_length=1, max_length=255),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[Product]:
    statement = (
        select(Product)
        .join(Product.business)
        .where(
            Product.is_active.is_(True),
            Product.category.has(Category.is_active.is_(True)),
            Business.verification_status == "approved",
            Business.is_verified.is_(True),
        )
    )
    if category_id is not None:
        category = db.get(Category, category_id)
        if category is None or not category.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found.",
            )
        category_ids = [
            category.id,
            *(child.id for child in category.children if child.is_active),
        ]
        statement = statement.where(Product.category_id.in_(category_ids))
    if business_id is not None:
        statement = statement.where(Product.business_id == business_id)
    if q and q.strip():
        statement = statement.where(Product.name.ilike(f"%{q.strip()}%"))
    return list(
        db.scalars(
            statement.order_by(Product.created_at.desc(), Product.id).offset(offset).limit(limit)
        ).all()
    )


@router.get("/{product_id}", response_model=ProductResponse)
def read_product(product_id: int, db: Session = Depends(get_db)) -> Product:
    product = db.scalar(
        select(Product)
        .join(Product.business)
        .where(
            Product.id == product_id,
            Product.is_active.is_(True),
            Product.category.has(Category.is_active.is_(True)),
            Business.verification_status == "approved",
            Business.is_verified.is_(True),
        )
    )
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )
    return product
