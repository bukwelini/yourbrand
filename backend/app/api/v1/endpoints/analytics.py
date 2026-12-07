from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, require_roles
from app.models import AnalyticsEvent, Business, User
from app.schemas.analytics import (
    BusinessAnalyticsResponse,
    ContactClickCreate,
)

router = APIRouter()


def _ensure_approved_business(db: Session, business_id: int) -> None:
    business_id_result = db.scalar(
        select(Business.id).where(
            Business.id == business_id,
            Business.verification_status == "approved",
            Business.is_verified.is_(True),
        )
    )
    if business_id_result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approved business not found.",
        )


@router.post(
    "/businesses/{business_id}/profile-views",
    status_code=status.HTTP_204_NO_CONTENT,
)
def track_profile_view(
    business_id: int,
    db: Session = Depends(get_db),
) -> Response:
    _ensure_approved_business(db, business_id)
    db.add(AnalyticsEvent(business_id=business_id, event_type="profile_view"))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/businesses/{business_id}/contact-clicks",
    status_code=status.HTTP_204_NO_CONTENT,
)
def track_contact_click(
    business_id: int,
    payload: ContactClickCreate,
    db: Session = Depends(get_db),
) -> Response:
    _ensure_approved_business(db, business_id)
    db.add(
        AnalyticsEvent(
            business_id=business_id,
            event_type=payload.event_type,
        )
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/me/businesses",
    response_model=list[BusinessAnalyticsResponse],
)
def read_my_business_analytics(
    current_user: User = Depends(require_roles("business_owner", "admin")),
    db: Session = Depends(get_db),
) -> list[BusinessAnalyticsResponse]:
    profile_views = (
        select(func.count(AnalyticsEvent.id))
        .where(
            AnalyticsEvent.business_id == Business.id,
            AnalyticsEvent.event_type == "profile_view",
        )
        .correlate(Business)
        .scalar_subquery()
    )
    contact_clicks = (
        select(func.count(AnalyticsEvent.id))
        .where(
            AnalyticsEvent.business_id == Business.id,
            AnalyticsEvent.event_type.in_(
                ("whatsapp", "phone", "email", "website")
            ),
        )
        .correlate(Business)
        .scalar_subquery()
    )
    statement = select(
        Business.id.label("business_id"),
        Business.name.label("business_name"),
        profile_views.label("profile_views"),
        contact_clicks.label("contact_clicks"),
    ).order_by(Business.id)
    if current_user.role != "admin":
        statement = statement.where(Business.owner_id == current_user.id)
    rows = db.execute(statement).all()
    return [
        BusinessAnalyticsResponse.model_validate(row._mapping)
        for row in rows
    ]
