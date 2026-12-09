from datetime import date

from sqlalchemy import (
    BigInteger,
    Boolean,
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

DEPARTURE_STATUSES = ("open", "closed", "cancelled")


class Tour(TimestampMixin, Base):
    __tablename__ = "tours"
    __table_args__ = (
        CheckConstraint("duration_days >= 1", name="duration_positive"),
        CheckConstraint("base_price_vnd >= 0", name="price_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    summary: Mapped[str] = mapped_column(String(500), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    province: Mapped[str] = mapped_column(String(80), index=True)
    duration_days: Mapped[int] = mapped_column(Integer)
    base_price_vnd: Mapped[int] = mapped_column(BigInteger)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)

    images: Mapped[list["TourImage"]] = relationship(
        back_populates="tour", cascade="all, delete-orphan", order_by="TourImage.position"
    )
    itinerary: Mapped[list["ItineraryDay"]] = relationship(
        back_populates="tour", cascade="all, delete-orphan", order_by="ItineraryDay.day_number"
    )
    departures: Mapped[list["Departure"]] = relationship(
        back_populates="tour", order_by="Departure.start_date"
    )


class TourImage(Base):
    __tablename__ = "tour_images"

    id: Mapped[int] = mapped_column(primary_key=True)
    tour_id: Mapped[int] = mapped_column(ForeignKey("tours.id", ondelete="CASCADE"), index=True)
    url: Mapped[str] = mapped_column(String(500))
    position: Mapped[int] = mapped_column(Integer, default=0)

    tour: Mapped[Tour] = relationship(back_populates="images")


class ItineraryDay(Base):
    __tablename__ = "itinerary_days"
    __table_args__ = (UniqueConstraint("tour_id", "day_number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tour_id: Mapped[int] = mapped_column(ForeignKey("tours.id", ondelete="CASCADE"), index=True)
    day_number: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")

    tour: Mapped[Tour] = relationship(back_populates="itinerary")


class Departure(TimestampMixin, Base):
    """Một lần khởi hành cụ thể của tour: ngày đi, giá, số chỗ."""

    __tablename__ = "departures"
    __table_args__ = (
        CheckConstraint("capacity >= 1", name="capacity_positive"),
        CheckConstraint("seats_booked >= 0 AND seats_booked <= capacity", name="seats_in_range"),
        CheckConstraint("price_vnd >= 0", name="price_non_negative"),
        CheckConstraint(f"status IN {DEPARTURE_STATUSES}", name="status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tour_id: Mapped[int] = mapped_column(ForeignKey("tours.id"), index=True)
    start_date: Mapped[date] = mapped_column(Date, index=True)
    price_vnd: Mapped[int] = mapped_column(BigInteger)
    capacity: Mapped[int] = mapped_column(Integer)
    seats_booked: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="open")

    tour: Mapped[Tour] = relationship(back_populates="departures")

    @property
    def seats_left(self) -> int:
        return self.capacity - self.seats_booked


class GuideAssignment(Base):
    __tablename__ = "guide_assignments"
    __table_args__ = (UniqueConstraint("departure_id", "guide_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    departure_id: Mapped[int] = mapped_column(
        ForeignKey("departures.id", ondelete="CASCADE"), index=True
    )
    guide_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
