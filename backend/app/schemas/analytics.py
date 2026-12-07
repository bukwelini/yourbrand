from typing import Literal

from pydantic import BaseModel, ConfigDict


class ContactClickCreate(BaseModel):
    event_type: Literal["whatsapp", "phone", "email", "website"]


class BusinessAnalyticsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    business_id: int
    business_name: str
    profile_views: int
    contact_clicks: int
