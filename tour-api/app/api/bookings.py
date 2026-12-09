from typing import Annotated

from fastapi import APIRouter, Header, status
from sqlalchemy import select

from app.api.deps import BookingSvc, CurrentUser, DbSession
from app.models import Booking
from app.schemas.booking import BookingCreate, BookingOut, BookingUpdate, QuoteIn
from app.schemas.pricing import QuoteResult

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("/quote", response_model=QuoteResult)
def quote(body: QuoteIn, user: CurrentUser, svc: BookingSvc) -> QuoteResult:
    """Báo giá trước khi đặt: tạm tính, giảm giá (nếu có mã), tổng tiền."""
    return svc.quote(user, body)


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    body: BookingCreate,
    user: CurrentUser,
    svc: BookingSvc,
    idempotency_key: Annotated[str | None, Header(max_length=64)] = None,
) -> Booking:
    return svc.create(user, body, idempotency_key)


@router.get("", response_model=list[BookingOut])
def my_bookings(user: CurrentUser, db: DbSession) -> list[Booking]:
    stmt = select(Booking).where(Booking.user_id == user.id).order_by(Booking.id.desc())
    return list(db.scalars(stmt))


@router.get("/{booking_id}", response_model=BookingOut)
def get_booking(booking_id: int, user: CurrentUser, svc: BookingSvc) -> Booking:
    return svc.get_for(user, booking_id)


@router.patch("/{booking_id}", response_model=BookingOut)
def update_booking(
    booking_id: int, body: BookingUpdate, user: CurrentUser, svc: BookingSvc
) -> Booking:
    """Sửa thông tin liên hệ. Chỉ chủ đơn, chỉ khi đơn đang chờ (thay user/update.php cũ)."""
    return svc.update(user, booking_id, body)


@router.post("/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(booking_id: int, user: CurrentUser, svc: BookingSvc) -> Booking:
    """Huỷ đơn: đổi trạng thái và trả lại chỗ (thay user/delete.php cũ vốn xoá hẳn đơn)."""
    return svc.cancel(user, booking_id)
