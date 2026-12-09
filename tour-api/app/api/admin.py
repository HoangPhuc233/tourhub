from datetime import date

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.api.deps import AdminUser, BookingSvc, DbSession
from app.models import Booking, Departure, Tour, User
from app.schemas.auth import UserOut
from app.schemas.booking import BookingOut
from app.schemas.tour import (
    DepartureAdminOut,
    DepartureCreate,
    DepartureUpdate,
    TourAdminOut,
    TourCreate,
    TourUpdate,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserOut])
def list_users(_: AdminUser, db: DbSession) -> list[User]:
    return list(db.scalars(select(User).order_by(User.id)))


# ---- tours ----
@router.get("/tours", response_model=list[TourAdminOut])
def list_all_tours(_: AdminUser, db: DbSession) -> list[Tour]:
    """Tất cả tour, kể cả bản nháp chưa xuất bản."""
    return list(db.scalars(select(Tour).order_by(Tour.id)))


@router.post("/tours", response_model=TourAdminOut, status_code=status.HTTP_201_CREATED)
def create_tour(body: TourCreate, _: AdminUser, db: DbSession) -> Tour:
    if db.scalar(select(Tour).where(Tour.slug == body.slug)):
        raise HTTPException(status_code=409, detail="Slug đã tồn tại")
    tour = Tour(**body.model_dump())
    db.add(tour)
    db.commit()
    db.refresh(tour)
    return tour


@router.patch("/tours/{tour_id}", response_model=TourAdminOut)
def update_tour(tour_id: int, body: TourUpdate, _: AdminUser, db: DbSession) -> Tour:
    tour = db.get(Tour, tour_id)
    if tour is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy tour")
    for field, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(tour, field, value)
    db.commit()
    db.refresh(tour)
    return tour


# ---- departures ----
@router.post(
    "/tours/{tour_id}/departures",
    response_model=DepartureAdminOut,
    status_code=status.HTTP_201_CREATED,
)
def create_departure(tour_id: int, body: DepartureCreate, _: AdminUser, db: DbSession) -> Departure:
    if db.get(Tour, tour_id) is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy tour")
    if body.start_date <= date.today():
        raise HTTPException(status_code=422, detail="Ngày khởi hành phải sau hôm nay")
    departure = Departure(tour_id=tour_id, seats_booked=0, status="open", **body.model_dump())
    db.add(departure)
    db.commit()
    db.refresh(departure)
    return departure


@router.patch("/departures/{departure_id}", response_model=DepartureAdminOut)
def update_departure(
    departure_id: int, body: DepartureUpdate, _: AdminUser, db: DbSession
) -> Departure:
    departure = db.scalar(select(Departure).where(Departure.id == departure_id).with_for_update())
    if departure is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy lịch khởi hành")
    if body.capacity is not None and body.capacity < departure.seats_booked:
        raise HTTPException(
            status_code=409,
            detail=f"Đã có {departure.seats_booked} chỗ được đặt, không giảm sức chứa thấp hơn",
        )
    for field, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(departure, field, value)
    db.commit()
    db.refresh(departure)
    return departure


# ---- bookings ----
@router.get("/bookings", response_model=list[BookingOut])
def list_bookings(
    _: AdminUser,
    db: DbSession,
    status_filter: str | None = Query(default=None, alias="status"),
) -> list[Booking]:
    stmt = select(Booking).order_by(Booking.id.desc())
    if status_filter:
        stmt = stmt.where(Booking.status == status_filter)
    return list(db.scalars(stmt))


@router.post("/bookings/{booking_id}/confirm", response_model=BookingOut)
def confirm_booking(booking_id: int, _: AdminUser, svc: BookingSvc) -> Booking:
    return svc.confirm(booking_id)
