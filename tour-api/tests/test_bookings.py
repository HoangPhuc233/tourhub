from datetime import date, timedelta

import pytest

from app.api.deps import get_promo_client
from app.clients.promo import PromoUnavailableError
from app.main import app
from app.models import Departure, Tour
from app.schemas.pricing import PromoQuote, RedeemResult
from tests.conftest import login, make_user


class FakePromo:
    """TourPromo giả: mã SALE10 giảm 10%, có thể giả lập sập."""

    def __init__(self, down: bool = False) -> None:
        self.down = down
        self.released: list[str] = []

    def quote(self, request):
        if self.down:
            raise PromoUnavailableError("down")
        if request.promo_code == "SALE10":
            return PromoQuote(valid=True, discount_vnd=request.subtotal_vnd // 10)
        return PromoQuote(valid=False, reason="Mã không tồn tại")

    def redeem(self, request):
        if self.down:
            raise PromoUnavailableError("down")
        return RedeemResult(
            redemption_id=f"r-{request.booking_id}", discount_vnd=request.subtotal_vnd // 10
        )

    def release(self, redemption_id):
        self.released.append(redemption_id)


@pytest.fixture
def promo():
    fake = FakePromo()
    app.dependency_overrides[get_promo_client] = lambda: fake
    yield fake


@pytest.fixture
def departure(db) -> Departure:
    tour = Tour(
        slug="da-lat",
        title="Đà Lạt",
        province="Lâm Đồng",
        duration_days=3,
        base_price_vnd=2_000_000,
        is_published=True,
    )
    dep = Departure(start_date=date.today() + timedelta(days=10), price_vnd=2_000_000, capacity=3)
    tour.departures = [dep]
    db.add(tour)
    db.commit()
    return dep


@pytest.fixture
def customer(client, db):
    make_user(db, "khach@example.com")
    return login(client, "khach@example.com")


def booking_body(departure_id: int, n: int = 2, promo_code: str | None = None) -> dict:
    return {
        "departure_id": departure_id,
        "travelers": [{"full_name": f"Khách {i}"} for i in range(n)],
        "contact_name": "Khách",
        "contact_phone": "0901234567",
        "promo_code": promo_code,
    }


def test_quote_with_promo(client, promo, departure, customer):
    r = client.post(
        "/bookings/quote",
        json={"departure_id": departure.id, "travelers": 2, "promo_code": "SALE10"},
        headers=customer,
    )
    assert r.status_code == 200
    assert r.json() == {
        "subtotal_vnd": 4_000_000,
        "discount_vnd": 400_000,
        "total_vnd": 3_600_000,
        "promo_code": "SALE10",
        "promo_status": "applied",
        "campaign_name": None,
        "message": None,
    }


def test_create_booking_takes_seats(client, db, promo, departure, customer):
    r = client.post("/bookings", json=booking_body(departure.id), headers=customer)
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "pending"
    assert body["total_vnd"] == 4_000_000
    assert body["code"].startswith("TH")
    assert len(body["travelers_list"]) == 2
    db.refresh(departure)
    assert departure.seats_booked == 2


def test_create_booking_with_promo_redeems(client, promo, departure, customer):
    r = client.post(
        "/bookings", json=booking_body(departure.id, promo_code="SALE10"), headers=customer
    )
    body = r.json()
    assert body["promo_status"] == "applied"
    assert body["discount_vnd"] == 400_000
    assert body["total_vnd"] == 3_600_000


def test_promo_down_books_at_full_price(client, promo, departure, customer):
    promo.down = True
    r = client.post(
        "/bookings", json=booking_body(departure.id, promo_code="SALE10"), headers=customer
    )
    assert r.status_code == 201
    assert r.json()["promo_status"] == "skipped"
    assert r.json()["total_vnd"] == 4_000_000


def test_overbooking_rejected(client, promo, departure, customer):
    assert (
        client.post("/bookings", json=booking_body(departure.id, 2), headers=customer).status_code
        == 201
    )
    r = client.post("/bookings", json=booking_body(departure.id, 2), headers=customer)
    assert r.status_code == 409
    assert "1 chỗ" in r.json()["detail"]


def test_closed_departure_rejected(client, db, promo, departure, customer):
    departure.status = "closed"
    db.commit()
    assert (
        client.post("/bookings", json=booking_body(departure.id), headers=customer).status_code
        == 409
    )


def test_idempotency_key_returns_same_booking(client, db, promo, departure, customer):
    headers = {**customer, "Idempotency-Key": "abc-123-xyz"}
    first = client.post("/bookings", json=booking_body(departure.id, 1), headers=headers)
    second = client.post("/bookings", json=booking_body(departure.id, 1), headers=headers)
    assert first.json()["id"] == second.json()["id"]
    db.refresh(departure)
    assert departure.seats_booked == 1


def test_cancel_releases_seats_and_promo(client, db, promo, departure, customer):
    created = client.post(
        "/bookings", json=booking_body(departure.id, promo_code="SALE10"), headers=customer
    ).json()
    r = client.post(f"/bookings/{created['id']}/cancel", headers=customer)
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"
    assert r.json()["promo_status"] == "released"
    assert promo.released == [f"r-{created['id']}"]
    db.refresh(departure)
    assert departure.seats_booked == 0
    again = client.post(f"/bookings/{created['id']}/cancel", headers=customer)
    assert again.status_code == 409


def test_other_user_cannot_see_edit_or_cancel(client, db, promo, departure, customer):
    created = client.post("/bookings", json=booking_body(departure.id), headers=customer).json()
    make_user(db, "nguoikhac@example.com")
    other = login(client, "nguoikhac@example.com")
    url = f"/bookings/{created['id']}"
    assert client.get(url, headers=other).status_code == 404
    assert client.patch(url, json={"note": "x"}, headers=other).status_code == 404
    assert client.post(f"{url}/cancel", headers=other).status_code == 404
    assert client.get("/bookings", headers=other).json() == []


def test_owner_can_edit_pending_only(client, db, promo, departure, customer):
    created = client.post("/bookings", json=booking_body(departure.id), headers=customer).json()
    url = f"/bookings/{created['id']}"
    r = client.patch(url, json={"note": "Ăn chay"}, headers=customer)
    assert r.json()["note"] == "Ăn chay"

    make_user(db, "admin@example.com", role="admin")
    admin = login(client, "admin@example.com")
    assert client.post(f"/admin/bookings/{created['id']}/confirm", headers=admin).status_code == 200
    assert client.patch(url, json={"note": "Đổi"}, headers=customer).status_code == 409


def test_booking_requires_login(client, departure):
    assert client.post("/bookings", json=booking_body(departure.id)).status_code == 401


def test_rejected_redeem_books_at_full_price(client, promo, departure, customer):
    from app.clients.promo import PromoRejectedError

    def reject(request):
        raise PromoRejectedError("Mã đã hết lượt sử dụng")

    promo.redeem = reject
    r = client.post(
        "/bookings", json=booking_body(departure.id, promo_code="SALE10"), headers=customer
    )
    assert r.status_code == 201
    assert r.json()["promo_status"] == "skipped"
    assert r.json()["total_vnd"] == 4_000_000
