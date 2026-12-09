from datetime import date

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import DbSession
from app.models import Tour
from app.schemas.tour import DepartureOut, ItineraryDayOut, TourDetail, TourSummary

router = APIRouter(prefix="/tours", tags=["tours"])


def _summary(tour: Tour) -> TourSummary:
    cover = tour.images[0].url if tour.images else None
    return TourSummary.model_validate(tour).model_copy(update={"cover_image": cover})


@router.get("", response_model=list[TourSummary])
def list_tours(
    db: DbSession,
    province: str | None = Query(default=None, description="Lọc theo tỉnh, ví dụ: Lâm Đồng"),
) -> list[TourSummary]:
    stmt = (
        select(Tour)
        .where(Tour.is_published.is_(True))
        .options(selectinload(Tour.images))
        .order_by(Tour.id)
    )
    if province:
        stmt = stmt.where(Tour.province == province)
    return [_summary(t) for t in db.scalars(stmt)]


@router.get("/{slug}", response_model=TourDetail)
def get_tour(slug: str, db: DbSession) -> TourDetail:
    tour = db.scalar(
        select(Tour)
        .where(Tour.slug == slug, Tour.is_published.is_(True))
        .options(
            selectinload(Tour.images),
            selectinload(Tour.itinerary),
            selectinload(Tour.departures),
        )
    )
    if tour is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy tour")
    today = date.today()
    return TourDetail(
        **_summary(tour).model_dump(),
        description=tour.description,
        images=[img.url for img in tour.images],
        itinerary=[ItineraryDayOut.model_validate(d) for d in tour.itinerary],
        departures=[
            DepartureOut.model_validate(d)
            for d in tour.departures
            if d.start_date >= today and d.status == "open"
        ],
    )
