from datetime import date

from pydantic import BaseModel, ConfigDict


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
