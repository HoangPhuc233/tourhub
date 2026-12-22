"""Request trùng Idempotency-Key lọt qua bước kiểm tra đầu: không được trả 500."""

from datetime import date, timedelta

import pytest

from app.models import Booking, Departure, Tour
from app.services.booking import BookingService
from tests.conftest import login, make_user


def make_departure(db, slug: str, capacity: int) -> Departure:
    tour = Tour(
        slug=slug,
        title=slug,
        summary="",
        province="Lâm Đồng",
        duration_days=1,
        base_price_vnd=1_000_000,
        is_published=True,
    )
    departure = Departure(
        tour=tour,
        start_date=date.today() + timedelta(days=30),
        price_vnd=1_000_000,
        capacity=capacity,
        seats_booked=0,
    )
    db.add(departure)
    db.commit()
    return departure


def body(departure_id: int) -> dict:
    return {
        "departure_id": departure_id,
        "travelers": [{"full_name": "Khách A"}],
        "contact_name": "Khách A",
        "contact_phone": "0900000000",
    }


def miss_first_lookups(monkeypatch, times: int) -> None:
    """Giả lập request kia chưa commit ở `times` lần tra cứu đầu."""
    real = BookingService._find_by_key
    calls = []

    def fake(self, user_id, key):
        calls.append(key)
        return None if len(calls) <= times else real(self, user_id, key)

    monkeypatch.setattr(BookingService, "_find_by_key", fake)


# (số lần tra cứu hụt, lịch thứ hai khác lịch đầu, số chỗ của lịch)
@pytest.mark.parametrize(
    ("misses", "other_departure", "capacity"),
    [(1, False, 1), (2, False, 5), (2, True, 5)],
    ids=["after-lock-last-seat", "unique-same-departure", "unique-other-departure"],
)
def test_duplicate_key_returns_first_booking(
    client, db, monkeypatch, misses, other_departure, capacity
):
    make_user(db, "a@tourhub.vn")
    first_departure = make_departure(db, "tour-1", capacity)
    second_departure = (
        make_departure(db, "tour-2", capacity) if other_departure else first_departure
    )
    first_id, second_id = first_departure.id, second_departure.id
    headers = {**login(client, "a@tourhub.vn"), "Idempotency-Key": "same-key"}

    first = client.post("/bookings", json=body(first_id), headers=headers)
    assert first.status_code == 201, first.text

    miss_first_lookups(monkeypatch, misses)
    second = client.post("/bookings", json=body(second_id), headers=headers)

    assert second.status_code == 201, second.text
    assert second.json()["id"] == first.json()["id"]
    assert db.query(Booking).count() == 1
    db.expire_all()
    assert db.get(Departure, first_id).seats_booked == 1
    if other_departure:
        assert db.get(Departure, second_id).seats_booked == 0
