from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    HttpUrl,
    model_validator,
)

from app.schemas.category import CategoryResponse


class BusinessServiceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None


class BusinessServiceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None

    @model_validator(mode="after")
    def validate_changes(self) -> "BusinessServiceUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("name cannot be null.")
        return self


class BusinessServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    created_at: datetime


class BusinessContactCreate(BaseModel):
    phone: str | None = Field(default=None, max_length=64)
    whatsapp: str | None = Field(default=None, max_length=64)
    email: EmailStr | None = None
    website: HttpUrl | None = None

    @model_validator(mode="after")
    def require_contact_method(self) -> "BusinessContactCreate":
        if not any((self.phone, self.whatsapp, self.email, self.website)):
            raise ValueError("At least one contact method is required.")
        return self


class BusinessContactUpdate(BaseModel):
    phone: str | None = Field(default=None, max_length=64)
    whatsapp: str | None = Field(default=None, max_length=64)
    email: EmailStr | None = None
    website: HttpUrl | None = None

    @model_validator(mode="after")
    def validate_changes(self) -> "BusinessContactUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        return self


class BusinessContactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    phone: str | None
    whatsapp: str | None
    email: EmailStr | None
    website: HttpUrl | None
    created_at: datetime


class BusinessImageCreate(BaseModel):
    image_url: HttpUrl


class BusinessImageUpdate(BaseModel):
    image_url: HttpUrl | None = None

    @model_validator(mode="after")
    def validate_changes(self) -> "BusinessImageUpdate":
        if "image_url" not in self.model_fields_set or self.image_url is None:
            raise ValueError("image_url must be provided.")
        return self


class BusinessImageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    image_url: str
    created_at: datetime


class BusinessCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_id: int = Field(gt=0)
    category_ids: list[int] = Field(default_factory=list)
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    state: str | None = Field(default=None, max_length=64)
    city: str | None = Field(default=None, max_length=128)
    location: str | None = Field(default=None, max_length=255)
    address: str | None = None
    website_url: HttpUrl | None = None
    services: list[BusinessServiceCreate] = Field(default_factory=list)
    contacts: list[BusinessContactCreate] = Field(default_factory=list)
    images: list[BusinessImageCreate] = Field(default_factory=list)


class BusinessUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_id: int | None = Field(default=None, gt=0)
    category_ids: list[int] | None = None
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    state: str | None = Field(default=None, max_length=64)
    city: str | None = Field(default=None, max_length=128)
    location: str | None = Field(default=None, max_length=255)
    address: str | None = None
    website_url: HttpUrl | None = None

    @model_validator(mode="after")
    def validate_changes(self) -> "BusinessUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        for field in ("category_id", "name"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")
        if "category_ids" in self.model_fields_set and (
            self.category_ids is None or not self.category_ids
        ):
            raise ValueError("category_ids must contain at least one category.")
        return self


class BusinessResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    category_id: int
    category_ids: list[int]
    categories: list[CategoryResponse]
    name: str
    description: str | None
    state: str | None
    city: str | None
    location: str | None
    address: str | None
    website_url: HttpUrl | None
    is_verified: bool
    verification_status: Literal["pending", "approved", "rejected"]
    created_at: datetime
    updated_at: datetime
    services: list[BusinessServiceResponse]
    contacts: list[BusinessContactResponse]
    images: list[BusinessImageResponse]


class BusinessVerificationUpdate(BaseModel):
    verification_status: Literal["pending", "approved", "rejected"]
