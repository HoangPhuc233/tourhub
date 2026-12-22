"""Nghiệp vụ đặt tour. Mọi thay đổi số chỗ đều khoá dòng departure (SELECT ... FOR UPDATE)."""

import secrets
import string
from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clients.promo import PromoClient, PromoRejectedError, PromoUnavailableError
from app.models import Booking, BookingTraveler, Departure, User
from app.schemas.booking import BookingCreate, BookingUpdate, QuoteIn
from app.schemas.pricing import QuoteRequest, QuoteResult, RedeemRequest
from app.services.pricing import PricingService


class BookingError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def _new_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "TH" + "".join(secrets.choice(alphabet) for _ in range(8))


class BookingService:
    def __init__(self, db: Session, promo_client: PromoClient) -> None:
        self.db = db
        self.promo = promo_client
        self.pricing = PricingService(promo_client)

    # ---- helpers ----
    def _lock_departure(self, departure_id: int) -> Departure:
        departure = self.db.scalar(
            select(Departure).where(Departure.id == departure_id).with_for_update()
        )
        if departure is None:
            raise BookingError(404, "Không tìm thấy lịch khởi hành")
        return departure

    def _find_by_key(self, user_id: int, idempotency_key: str | None) -> Booking | None:
        if not idempotency_key:
            return None
        return self.db.scalar(
            select(Booking).where(
                Booking.user_id == user_id, Booking.idempotency_key == idempotency_key
            )
        )

    @staticmethod
    def _check_bookable(departure: Departure, travelers: int) -> None:
        if departure.status != "open" or departure.start_date <= date.today():
            raise BookingError(409, "Lịch khởi hành này không còn nhận đặt")
        if departure.seats_left < travelers:
            raise BookingError(409, f"Chỉ còn {departure.seats_left} chỗ")

    def _quote(self, user: User, departure: Departure, travelers: int, code: str | None):
        return self.pricing.quote(
            QuoteRequest(
                user_id=user.id,
                tour_id=departure.tour_id,
                departure_id=departure.id,
                travelers=travelers,
                subtotal_vnd=departure.price_vnd * travelers,
                promo_code=code,
                departure_date=departure.start_date,
            )
        )

    # ---- use cases ----
    def quote(self, user: User, body: QuoteIn) -> QuoteResult:
        departure = self.db.get(Departure, body.departure_id)
        if departure is None:
            raise BookingError(404, "Không tìm thấy lịch khởi hành")
        self._check_bookable(departure, body.travelers)
        return self._quote(user, departure, body.travelers, body.promo_code)

    def create(self, user: User, body: BookingCreate, idempotency_key: str | None) -> Booking:
        user_id = user.id  # đọc trước: sau rollback, đối tượng user phải nạp lại
        if existing := self._find_by_key(user_id, idempotency_key):
            return existing

        travelers = len(body.travelers)
        departure = self._lock_departure(body.departure_id)
        # Hỏi lại sau khi có khoá: request cùng key có thể vừa commit trong lúc mình chờ
        # (và lấy mất chỗ cuối, khiến bước kiểm tra chỗ bên dưới trả 409 sai).
        if existing := self._find_by_key(user_id, idempotency_key):
            self.db.rollback()  # nhả khoá ngay
            return existing
        self._check_bookable(departure, travelers)
        quote = self._quote(user, departure, travelers, body.promo_code)

        booking = Booking(
            code=_new_code(),
            user_id=user.id,
            departure_id=departure.id,
            travelers=travelers,
            subtotal_vnd=quote.subtotal_vnd,
            discount_vnd=0,
            total_vnd=quote.subtotal_vnd,
            promo_code=body.promo_code,
            promo_status=quote.promo_status,
            status="pending",
            contact_name=body.contact_name,
            contact_phone=body.contact_phone,
            note=body.note,
            idempotency_key=idempotency_key,
            travelers_list=[BookingTraveler(**t.model_dump()) for t in body.travelers],
        )
        departure.seats_booked += travelers
        self.db.add(booking)
        try:
            self.db.flush()  # cần booking.id để gửi sang TourPromo
        except IntegrityError:
            # Hai request cùng key nhưng khác lịch thì không chờ khoá của nhau;
            # ràng buộc unique chặn request đến sau. Trả về đơn đã tạo.
            self.db.rollback()
            if existing := self._find_by_key(user_id, idempotency_key):
                return existing
            raise

        if quote.promo_status == "applied":
            try:
                redeemed = self.promo.redeem(
                    RedeemRequest(
                        booking_id=booking.id,
                        user_id=user.id,
                        tour_id=departure.tour_id,
                        travelers=travelers,
                        subtotal_vnd=booking.subtotal_vnd,
                        promo_code=body.promo_code,
                        departure_date=departure.start_date,
                        idempotency_key=f"booking-{booking.code}",
                    )
                )
                booking.discount_vnd = min(redeemed.discount_vnd, booking.subtotal_vnd)
                booking.total_vnd = booking.subtotal_vnd - booking.discount_vnd
                booking.promo_redemption_id = redeemed.redemption_id
            except (PromoUnavailableError, PromoRejectedError):
                # Khuyến mãi lỗi hoặc vừa hết lượt: vẫn đặt được, tính giá gốc.
                booking.promo_status = "skipped" if body.promo_code else "none"

        self.db.commit()
        self.db.refresh(booking)
        return booking

    def get_for(self, user: User, booking_id: int) -> Booking:
        booking = self.db.get(Booking, booking_id)
        # Trả 404 thay vì 403 để không lộ đơn của người khác có tồn tại hay không.
        if booking is None or (booking.user_id != user.id and user.role != "admin"):
            raise BookingError(404, "Không tìm thấy đơn")
        return booking

    def update(self, user: User, booking_id: int, body: BookingUpdate) -> Booking:
        booking = self.get_for(user, booking_id)
        if booking.user_id != user.id:
            raise BookingError(404, "Không tìm thấy đơn")
        if booking.status != "pending":
            raise BookingError(409, "Chỉ sửa được đơn đang chờ xác nhận")
        for field, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
            setattr(booking, field, value)
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def cancel(self, user: User, booking_id: int) -> Booking:
        booking = self.get_for(user, booking_id)
        if booking.status == "cancelled":
            raise BookingError(409, "Đơn đã được huỷ trước đó")
        departure = self._lock_departure(booking.departure_id)
        departure.seats_booked -= booking.travelers
        booking.status = "cancelled"
        if booking.promo_redemption_id:
            try:
                self.promo.release(booking.promo_redemption_id)
                booking.promo_status = "released"
            except PromoUnavailableError:
                pass  # giữ "applied"; job đối soát sẽ trả mã sau
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def confirm(self, booking_id: int) -> Booking:
        booking = self.db.get(Booking, booking_id)
        if booking is None:
            raise BookingError(404, "Không tìm thấy đơn")
        if booking.status != "pending":
            raise BookingError(409, "Chỉ xác nhận được đơn đang chờ")
        booking.status = "confirmed"
        self.db.commit()
        self.db.refresh(booking)
        return booking
