"""ORM models. Các bảng (users, tours, departures, bookings...) được thêm từ tuần 2."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
