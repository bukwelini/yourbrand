from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_db
from app.core.security import (
    create_access_token,
    hash_password,
    is_legacy_password_hash,
    verify_password,
)
from app.models import User
from app.schemas.user import AuthResponse, LoginRequest, UserCreate

router = APIRouter()
RegisterRole = Literal["customer", "business_owner"]


def _auth_response(user: User) -> AuthResponse:
    return AuthResponse(
        access_token=create_access_token(user.id),
        expires_in=settings.access_token_expire_minutes * 60,
        user=user,
    )


def _register_user(
    payload: UserCreate,
    db: Session,
    role: RegisterRole,
) -> AuthResponse:
    email = str(payload.email)
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name,
        email=email,
        password_hash=hash_password(payload.password.get_secret_value()),
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _auth_response(user)


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
@router.post(
    "/register/customer",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_customer(
    payload: UserCreate, db: Session = Depends(get_db)
) -> AuthResponse:
    return _register_user(payload, db, "customer")


@router.post(
    "/register/business-owner",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_business_owner(
    payload: UserCreate, db: Session = Depends(get_db)
) -> AuthResponse:
    return _register_user(payload, db, "business_owner")


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user = db.scalar(select(User).where(User.email == str(payload.email)))
    password = payload.password.get_secret_value()
    if (
        user is None
        or not user.is_active
        or not verify_password(password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if (
        is_legacy_password_hash(user.password_hash)
        and len(password.encode("utf-8")) <= 72
    ):
        user.password_hash = hash_password(password)
        db.commit()

    return _auth_response(user)
