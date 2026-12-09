from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.pricing import QuoteResult

PHONE = r"^\+?[0-9]{8,15}$"


class QuoteIn(BaseModel):
    departure_id: int
    travelers: int = Field(ge=1, le=50)
    promo_code: str | None = Field(default=None, min_length=1, max_length=32)


class TravelerIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)
    birth_date: date | None = None
    id_number: str | None = Field(default=None, max_length=20)


class BookingCreate(BaseModel):
    departure_id: int
    travelers: list[TravelerIn] = Field(min_length=1, max_length=50)
    contact_name: str = Field(min_length=1, max_length=120)
    contact_phone: str = Field(pattern=PHONE)
    note: str = Field(default="", max_length=1000)
    promo_code: str | None = Field(default=None, min_length=1, max_length=32)


class BookingUpdate(BaseModel):
    contact_name: str | None = Field(default=None, min_length=1, max_length=120)
    contact_phone: str | None = Field(default=None, pattern=PHONE)
    note: str | None = Field(default=None, max_length=1000)


class TravelerOut(TravelerIn):
    model_config = ConfigDict(from_attributes=True)


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    user_id: int
    departure_id: int
    travelers: int
    subtotal_vnd: int
    discount_vnd: int
    total_vnd: int
    promo_code: str | None
    promo_status: str
    status: str
    contact_name: str
    contact_phone: str
    note: str
    created_at: datetime
    travelers_list: list[TravelerOut]


__all__ = ["BookingCreate", "BookingOut", "BookingUpdate", "QuoteIn", "QuoteResult", "TravelerIn"]
