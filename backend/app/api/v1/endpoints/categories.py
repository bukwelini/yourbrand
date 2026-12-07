from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, require_roles
from app.models import Category, User
from app.schemas.category import CategoryCreate, CategoryResponse, CategoryUpdate

router = APIRouter()


def _get_category(db: Session, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )
    return category


def _validate_parent(
    db: Session,
    parent_id: int | None,
    category: Category | None = None,
) -> None:
    if parent_id is None:
        return
    if category is not None and category.id == parent_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A category cannot be its own parent.",
        )
    parent = db.get(Category, parent_id)
    if parent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Parent category not found.",
        )
    if not parent.is_active:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="An active subcategory must have an active parent category.",
        )
    if parent.parent_id is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Categories can only be nested one level deep.",
        )
    if category is not None and category.children:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A parent category with subcategories cannot become a subcategory.",
        )


def _validate_unique_name(
    db: Session,
    name: str,
    category_id: int | None = None,
) -> None:
    statement = select(Category.id).where(
        func.lower(Category.name) == name.strip().lower()
    )
    if category_id is not None:
        statement = statement.where(Category.id != category_id)
    if db.scalar(statement) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A category with this name already exists.",
        )


def _normalized_name(name: str) -> str:
    normalized = name.strip()
    if not normalized:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Category name cannot be empty.",
        )
    return normalized


@router.get("", response_model=list[CategoryResponse])
def list_categories(
    parent_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
) -> list[Category]:
    statement = select(Category).where(Category.is_active.is_(True))
    if parent_id is not None:
        statement = statement.where(Category.parent_id == parent_id)
    return list(db.scalars(statement.order_by(Category.name, Category.id)).all())


@router.get("/admin/all", response_model=list[CategoryResponse])
def list_all_categories(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list[Category]:
    statement = select(Category)
    return list(db.scalars(statement.order_by(Category.name, Category.id)).all())


@router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    payload: CategoryCreate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> Category:
    _validate_parent(db, payload.parent_id)
    name = _normalized_name(payload.name)
    _validate_unique_name(db, name)
    category_data = payload.model_dump()
    category_data["name"] = name
    category = Category(**category_data)
    db.add(category)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The category conflicts with an existing category.",
        ) from error
    db.refresh(category)
    return category


@router.get("/{category_id}", response_model=CategoryResponse)
def read_category(category_id: int, db: Session = Depends(get_db)) -> Category:
    category = _get_category(db, category_id)
    if not category.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )
    return category


@router.patch("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> Category:
    category = _get_category(db, category_id)
    changes = payload.model_dump(exclude_unset=True)
    if "parent_id" in changes:
        _validate_parent(db, changes["parent_id"], category)
    elif changes.get("is_active") is True and category.parent_id is not None:
        _validate_parent(db, category.parent_id, category)
    if (
        changes.get("is_active") is False
        and any(child.is_active for child in category.children)
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Deactivate active subcategories before archiving this parent.",
        )
    if "name" in changes:
        changes["name"] = _normalized_name(changes["name"])
        _validate_unique_name(db, changes["name"], category.id)
    for field, value in changes.items():
        setattr(category, field, value)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The category conflicts with an existing category.",
        ) from error
    db.refresh(category)
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> Response:
    category = _get_category(db, category_id)
    if category.children:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Remove or reassign subcategories before deleting this category.",
        )
    if category.businesses or category.assigned_businesses or category.products:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Categories assigned to businesses or products cannot be deleted.",
        )
    db.delete(category)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This category is still in use and cannot be deleted.",
        ) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
