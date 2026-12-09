"""Hợp đồng giá giữa tour-api và TourPromo. Mọi số tiền là số nguyên VND."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator

PromoStatus = Literal["none", "applied", "skipped"]


class QuoteRequest(BaseModel):
    user_id: int
    tour_id: int
    departure_id: int
    travelers: int = Field(ge=1, le=50)
    subtotal_vnd: int = Field(ge=0)
    promo_code: str | None = Field(default=None, min_length=1, max_length=32)
    departure_date: date | None = None  # cần cho luật "đặt sớm"


class PromoQuote(BaseModel):
    """Câu trả lời của TourPromo: ưu đãi tốt nhất (mã nhập tay hoặc ưu đãi tự động)."""

    valid: bool
    discount_vnd: int = Field(default=0, ge=0)
    reason: str | None = None
    campaign_name: str | None = None


class QuoteResult(BaseModel):
    subtotal_vnd: int = Field(ge=0)
    discount_vnd: int = Field(ge=0)
    total_vnd: int = Field(ge=0)
    promo_code: str | None = None
    promo_status: PromoStatus
    campaign_name: str | None = None
    message: str | None = None

    @model_validator(mode="after")
    def check_total(self) -> "QuoteResult":
        if self.total_vnd != self.subtotal_vnd - self.discount_vnd:
            raise ValueError("total_vnd phải bằng subtotal_vnd - discount_vnd")
        return self


class RedeemRequest(BaseModel):
    booking_id: int
    user_id: int
    tour_id: int
    travelers: int = Field(ge=1, le=50)
    subtotal_vnd: int = Field(ge=0)
    promo_code: str | None = None
    departure_date: date | None = None
    idempotency_key: str = Field(min_length=8, max_length=64)


class RedeemResult(BaseModel):
    redemption_id: str
    discount_vnd: int = Field(ge=0)
