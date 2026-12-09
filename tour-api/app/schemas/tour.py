from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TourSummary(ORMModel):
    id: int
    slug: str
    title: str
    summary: str
    province: str
    duration_days: int
    base_price_vnd: int
    cover_image: str | None = None


class ItineraryDayOut(ORMModel):
    day_number: int
    title: str
    description: str


class DepartureOut(ORMModel):
    id: int
    start_date: date
    price_vnd: int
    capacity: int
    seats_left: int
    status: str


class TourDetail(TourSummary):
    description: str
    images: list[str]
    itinerary: list[ItineraryDayOut]
    departures: list[DepartureOut]


class TourCreate(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=160)
    title: str = Field(min_length=1, max_length=200)
    summary: str = Field(default="", max_length=500)
    description: str = ""
    province: str = Field(min_length=1, max_length=80)
    duration_days: int = Field(ge=1, le=60)
    base_price_vnd: int = Field(ge=0)
    is_published: bool = False


class TourUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    summary: str | None = Field(default=None, max_length=500)
    description: str | None = None
    province: str | None = Field(default=None, min_length=1, max_length=80)
    duration_days: int | None = Field(default=None, ge=1, le=60)
    base_price_vnd: int | None = Field(default=None, ge=0)
    is_published: bool | None = None


class TourAdminOut(ORMModel):
    id: int
    slug: str
    title: str
    province: str
    duration_days: int
    base_price_vnd: int
    is_published: bool


class DepartureCreate(BaseModel):
    start_date: date
    price_vnd: int = Field(ge=0)
    capacity: int = Field(ge=1, le=500)


class DepartureUpdate(BaseModel):
    price_vnd: int | None = Field(default=None, ge=0)
    capacity: int | None = Field(default=None, ge=1, le=500)
    status: Literal["open", "closed", "cancelled"] | None = None


class DepartureAdminOut(DepartureOut):
    tour_id: int
    seats_booked: int
