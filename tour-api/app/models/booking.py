from datetime import date

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

BOOKING_STATUSES = ("pending", "confirmed", "cancelled")
PROMO_STATUSES = ("none", "applied", "skipped", "released")


class Booking(TimestampMixin, Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("travelers >= 1", name="travelers_positive"),
        CheckConstraint(
            "discount_vnd >= 0 AND discount_vnd <= subtotal_vnd", name="discount_range"
        ),
        CheckConstraint("total_vnd = subtotal_vnd - discount_vnd", name="total_matches"),
        CheckConstraint(f"status IN {BOOKING_STATUSES}", name="status"),
        CheckConstraint(f"promo_status IN {PROMO_STATUSES}", name="promo_status"),
        UniqueConstraint("user_id", "idempotency_key", name="uq_bookings_user_idempotency"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    departure_id: Mapped[int] = mapped_column(ForeignKey("departures.id"), index=True)
    travelers: Mapped[int] = mapped_column(Integer)
    subtotal_vnd: Mapped[int] = mapped_column(BigInteger)
    discount_vnd: Mapped[int] = mapped_column(BigInteger, default=0)
    total_vnd: Mapped[int] = mapped_column(BigInteger)
    promo_code: Mapped[str | None] = mapped_column(String(32))
    promo_status: Mapped[str] = mapped_column(String(20), default="none")
    promo_redemption_id: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    contact_name: Mapped[str] = mapped_column(String(120))
    contact_phone: Mapped[str] = mapped_column(String(20))
    note: Mapped[str] = mapped_column(Text, default="")
    # Gửi lại cùng Idempotency-Key (bấm "Đặt" 2 lần) trả về đơn cũ, không tạo đơn mới.
    idempotency_key: Mapped[str | None] = mapped_column(String(64))

    travelers_list: Mapped[list["BookingTraveler"]] = relationship(
        back_populates="booking", cascade="all, delete-orphan"
    )


class BookingTraveler(Base):
    __tablename__ = "booking_travelers"

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id", ondelete="CASCADE"), index=True
    )
    full_name: Mapped[str] = mapped_column(String(120))
    birth_date: Mapped[date | None] = mapped_column(Date)
    id_number: Mapped[str | None] = mapped_column(String(20))

    booking: Mapped[Booking] = relationship(back_populates="travelers_list")
