import logging

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.data.nigeria_locations import has_nigeria_city, has_nigeria_state
from app.core.dependencies import get_current_user, get_db, require_roles
from app.models import (
    Business,
    BusinessContact,
    BusinessImage,
    BusinessService,
    Category,
    Product,
    User,
)
from app.schemas.business import (
    BusinessContactCreate,
    BusinessContactResponse,
    BusinessContactUpdate,
    BusinessCreate,
    BusinessImageResponse,
    BusinessResponse,
    BusinessServiceCreate,
    BusinessServiceResponse,
    BusinessServiceUpdate,
    BusinessUpdate,
    BusinessVerificationUpdate,
)
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate
from app.services.business_media import (
    delete_stored_business_image,
    store_business_image,
)

router = APIRouter()
logger = logging.getLogger(__name__)

_business_details = (
    selectinload(Business.services),
    selectinload(Business.contacts),
    selectinload(Business.images),
    selectinload(Business.categories),
)


def _get_business(db: Session, business_id: int) -> Business:
    business = db.scalar(
        select(Business)
        .options(*_business_details)
        .where(Business.id == business_id)
    )
    if business is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found.",
        )
    return business


def _validate_nigeria_location(state: str | None, city: str | None) -> None:
    if state is not None and not has_nigeria_state(state):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Select a valid Nigerian state.",
        )
    if city is not None and (
        state is None or not has_nigeria_city(state, city)
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Select a city that belongs to the selected state.",
        )


def _get_approved_business(db: Session, business_id: int) -> Business:
    business = db.scalar(
        select(Business)
        .options(*_business_details)
        .where(
            Business.id == business_id,
            Business.verification_status == "approved",
            Business.is_verified.is_(True),
        )
    )
    if business is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approved business not found.",
        )
    return business


def _ensure_owner_or_admin(business: Business, user: User) -> None:
    if user.role != "admin" and (
        user.role != "business_owner" or business.owner_id != user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to modify this business.",
        )


def _get_managed_business(
    db: Session,
    business_id: int,
    user: User,
) -> Business:
    business = _get_business(db, business_id)
    _ensure_owner_or_admin(business, user)
    return business


@router.get("", response_model=list[BusinessResponse])
def list_businesses(
    category_id: int | None = Query(default=None, gt=0),
    q: str | None = Query(default=None, min_length=1, max_length=255),
    location: str | None = Query(default=None, min_length=1, max_length=255),
    state: str | None = Query(default=None, min_length=1, max_length=64),
    city: str | None = Query(default=None, min_length=1, max_length=128),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[Business]:
    state = state.strip() if state is not None else None
    city = city.strip() if city is not None else None
    _validate_nigeria_location(state, city)
    if city is not None and state is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A state must be selected when filtering by city.",
        )
    statement = (
        select(Business)
        .options(*_business_details)
        .where(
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
        statement = statement.where(
            or_(
                Business.category_id.in_(category_ids),
                Business.categories.any(Category.id.in_(category_ids)),
            )
        )
    if q and q.strip():
        statement = statement.where(Business.name.ilike(f"%{q.strip()}%"))
    if location and location.strip():
        location_pattern = f"%{location.strip()}%"
        statement = statement.where(
            or_(
                Business.location.ilike(location_pattern),
                Business.address.ilike(location_pattern),
            )
        )
    if state is not None:
        statement = statement.where(Business.state == state)
    if city is not None:
        statement = statement.where(Business.city == city)
    return list(
        db.scalars(statement.order_by(Business.id).offset(offset).limit(limit)).all()
    )


@router.get("/mine", response_model=list[BusinessResponse])
def list_my_businesses(
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> list[Business]:
    statement = select(Business).options(*_business_details)
    if current_user.role != "admin":
        statement = statement.where(Business.owner_id == current_user.id)
    return list(db.scalars(statement.order_by(Business.id)).all())


@router.get("/admin/all", response_model=list[BusinessResponse])
def list_all_businesses(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list[Business]:
    statement = (
        select(Business)
        .options(*_business_details)
        .order_by(Business.id)
    )
    return list(db.scalars(statement).all())


@router.post(
    "",
    response_model=BusinessResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_business(
    payload: BusinessCreate,
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> Business:
    _validate_nigeria_location(payload.state, payload.city)
    selected_ids = list(dict.fromkeys([payload.category_id, *payload.category_ids]))
    selected_categories = list(
        db.scalars(
            select(Category).where(
                Category.id.in_(selected_ids),
                Category.is_active.is_(True),
            )
        ).all()
    )
    if len(selected_categories) != len(selected_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )
    values = payload.model_dump(
        exclude={"services", "contacts", "images", "category_ids"}, mode="json"
    )
    business = Business(
        **values,
        owner_id=current_user.id,
        categories=selected_categories,
        services=[
            BusinessService(**service.model_dump())
            for service in payload.services
        ],
        contacts=[
            BusinessContact(**contact.model_dump(mode="json"))
            for contact in payload.contacts
        ],
        images=[
            BusinessImage(**image.model_dump(mode="json"))
            for image in payload.images
        ],
    )
    db.add(business)
    db.commit()
    return _get_business(db, business.id)


@router.get("/{business_id}", response_model=BusinessResponse)
def read_business(business_id: int, db: Session = Depends(get_db)) -> Business:
    return _get_approved_business(db, business_id)


@router.patch("/{business_id}", response_model=BusinessResponse)
def update_business(
    business_id: int,
    payload: BusinessUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Business:
    business = _get_business(db, business_id)
    _ensure_owner_or_admin(business, current_user)

    changes = payload.model_dump(exclude_unset=True, mode="json")
    category_ids = changes.pop("category_ids", None)
    if (
        "state" in changes
        and changes["state"] != business.state
        and "city" not in changes
    ):
        changes["city"] = None
    _validate_nigeria_location(
        changes.get("state", business.state),
        changes.get("city", business.city),
    )
    primary_category_id = changes.get("category_id")
    selected_ids = category_ids
    if selected_ids is None and primary_category_id is not None:
        selected_ids = [
            item_id
            for item_id in business.category_ids
            if item_id != business.category_id
        ]
        selected_ids.append(primary_category_id)
    if selected_ids is not None and primary_category_id is not None:
        selected_ids = list(dict.fromkeys([primary_category_id, *selected_ids]))
    elif selected_ids is not None:
        selected_ids = list(dict.fromkeys(selected_ids))
        changes["category_id"] = selected_ids[0]
    if selected_ids is not None:
        categories = list(
            db.scalars(
                select(Category).where(
                    Category.id.in_(selected_ids),
                    Category.is_active.is_(True),
                )
            ).all()
        )
    else:
        categories = []
    if selected_ids is not None and len(categories) != len(selected_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )
    if selected_ids is not None:
        business.categories = categories
    for field, value in changes.items():
        setattr(business, field, value)
    db.commit()
    return _get_business(db, business.id)


@router.patch(
    "/{business_id}/verification",
    response_model=BusinessResponse,
)
def update_business_verification(
    business_id: int,
    payload: BusinessVerificationUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> Business:
    business = _get_business(db, business_id)
    business.verification_status = payload.verification_status
    business.is_verified = payload.verification_status == "approved"
    db.commit()
    return _get_business(db, business_id)


@router.delete("/{business_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_business(
    business_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    business = _get_managed_business(db, business_id, current_user)
    image_urls = [image.image_url for image in business.images]
    db.delete(business)
    db.commit()
    for image_url in image_urls:
        delete_stored_business_image(image_url)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{business_id}/services",
    response_model=list[BusinessServiceResponse],
)
def list_business_services(
    business_id: int,
    db: Session = Depends(get_db),
) -> list[BusinessService]:
    return _get_business(db, business_id).services


@router.post(
    "/{business_id}/services",
    response_model=BusinessServiceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_business_service(
    business_id: int,
    payload: BusinessServiceCreate,
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> BusinessService:
    business = _get_managed_business(db, business_id, current_user)
    service = BusinessService(business=business, **payload.model_dump())
    db.add(service)
    db.commit()
    db.refresh(service)
    return service


@router.patch(
    "/{business_id}/services/{service_id}",
    response_model=BusinessServiceResponse,
)
def update_business_service(
    business_id: int,
    service_id: int,
    payload: BusinessServiceUpdate,
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> BusinessService:
    business = _get_managed_business(db, business_id, current_user)
    service = next(
        (item for item in business.services if item.id == service_id),
        None,
    )
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business service not found.",
        )
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(service, field, value)
    db.commit()
    db.refresh(service)
    return service


@router.delete(
    "/{business_id}/services/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_business_service(
    business_id: int,
    service_id: int,
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> Response:
    business = _get_managed_business(db, business_id, current_user)
    service = next(
        (item for item in business.services if item.id == service_id),
        None,
    )
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business service not found.",
        )
    db.delete(service)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{business_id}/contacts",
    response_model=list[BusinessContactResponse],
)
def list_business_contacts(
    business_id: int,
    db: Session = Depends(get_db),
) -> list[BusinessContact]:
    return _get_business(db, business_id).contacts


@router.post(
    "/{business_id}/contacts",
    response_model=BusinessContactResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_business_contact(
    business_id: int,
    payload: BusinessContactCreate,
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> BusinessContact:
    business = _get_managed_business(db, business_id, current_user)
    contact = BusinessContact(
        business=business,
        **payload.model_dump(mode="json"),
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


@router.patch(
    "/{business_id}/contacts/{contact_id}",
    response_model=BusinessContactResponse,
)
def update_business_contact(
    business_id: int,
    contact_id: int,
    payload: BusinessContactUpdate,
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> BusinessContact:
    business = _get_managed_business(db, business_id, current_user)
    contact = next(
        (item for item in business.contacts if item.id == contact_id),
        None,
    )
    if contact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business contact not found.",
        )
    for field, value in payload.model_dump(
        exclude_unset=True, mode="json"
    ).items():
        setattr(contact, field, value)
    db.commit()
    db.refresh(contact)
    return contact


@router.delete(
    "/{business_id}/contacts/{contact_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_business_contact(
    business_id: int,
    contact_id: int,
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> Response:
    business = _get_managed_business(db, business_id, current_user)
    contact = next(
        (item for item in business.contacts if item.id == contact_id),
        None,
    )
    if contact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business contact not found.",
        )
    db.delete(contact)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{business_id}/images",
    response_model=list[BusinessImageResponse],
)
def list_business_images(
    business_id: int,
    db: Session = Depends(get_db),
) -> list[BusinessImage]:
    return _get_business(db, business_id).images


@router.post(
    "/{business_id}/images",
    response_model=BusinessImageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_business_image(
    business_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> BusinessImage:
    business = _get_managed_business(db, business_id, current_user)
    image_url = await store_business_image(file)
    image = BusinessImage(business=business, image_url=image_url)
    db.add(image)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        try:
            delete_stored_business_image(image_url)
        except OSError:
            logger.exception("Could not remove an unreferenced uploaded image.")
        raise
    db.refresh(image)
    return image


@router.delete(
    "/{business_id}/images/{image_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_business_image(
    business_id: int,
    image_id: int,
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> Response:
    business = _get_managed_business(db, business_id, current_user)
    image = next(
        (item for item in business.images if item.id == image_id),
        None,
    )
    if image is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business image not found.",
        )
    image_url = image.image_url
    db.delete(image)
    db.commit()
    delete_stored_business_image(image_url)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _validate_product_category(
    db: Session,
    business: Business,
    category_id: int,
) -> Category:
    category = db.get(Category, category_id)
    if category is None or not category.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found.",
        )
    assigned_ids = set(business.category_ids)
    if category.id not in assigned_ids and category.parent_id not in assigned_ids:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Products must use a category assigned to the business.",
        )
    return category


@router.get(
    "/{business_id}/products",
    response_model=list[ProductResponse],
)
def list_managed_business_products(
    business_id: int,
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> list[Product]:
    business = _get_managed_business(db, business_id, current_user)
    return list(
        db.scalars(
            select(Product).where(Product.business_id == business.id).order_by(Product.id)
        ).all()
    )


@router.post(
    "/{business_id}/products",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_business_product(
    business_id: int,
    payload: ProductCreate,
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> Product:
    business = _get_managed_business(db, business_id, current_user)
    category = _validate_product_category(db, business, payload.category_id)
    product = Product(
        business=business,
        category=category,
        name=payload.name,
        description=payload.description,
        price=payload.price,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.patch(
    "/{business_id}/products/{product_id}",
    response_model=ProductResponse,
)
def update_business_product(
    business_id: int,
    product_id: int,
    payload: ProductUpdate,
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> Product:
    business = _get_managed_business(db, business_id, current_user)
    product = db.scalar(
        select(Product).where(
            Product.id == product_id,
            Product.business_id == business.id,
        )
    )
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )
    changes = payload.model_dump(exclude_unset=True)
    category_id = changes.pop("category_id", None)
    if category_id is not None:
        product.category = _validate_product_category(db, business, category_id)
    for field, value in changes.items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


@router.delete(
    "/{business_id}/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_business_product(
    business_id: int,
    product_id: int,
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> Response:
    business = _get_managed_business(db, business_id, current_user)
    product = db.scalar(
        select(Product).where(
            Product.id == product_id,
            Product.business_id == business.id,
        )
    )
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )
    db.delete(product)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
