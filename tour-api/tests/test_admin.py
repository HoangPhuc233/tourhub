from datetime import date, timedelta

import pytest

from tests.conftest import login, make_user

TOUR = {
    "slug": "hue-2n1d",
    "title": "Huế 2 ngày 1 đêm",
    "province": "Thừa Thiên Huế",
    "duration_days": 2,
    "base_price_vnd": 1_500_000,
}


@pytest.fixture
def admin(client, db):
    make_user(db, "admin@example.com", role="admin")
    return login(client, "admin@example.com")


def test_admin_creates_tour_draft_then_publishes(client, admin):
    r = client.post("/admin/tours", json=TOUR, headers=admin)
    assert r.status_code == 201
    tour_id = r.json()["id"]
    assert client.get("/tours").json() == []

    client.patch(f"/admin/tours/{tour_id}", json={"is_published": True}, headers=admin)
    assert [t["slug"] for t in client.get("/tours").json()] == ["hue-2n1d"]


def test_duplicate_slug_conflict(client, admin):
    client.post("/admin/tours", json=TOUR, headers=admin)
    assert client.post("/admin/tours", json=TOUR, headers=admin).status_code == 409


def test_invalid_slug_rejected(client, admin):
    r = client.post("/admin/tours", json={**TOUR, "slug": "Huế 2N1Đ"}, headers=admin)
    assert r.status_code == 422


def test_departure_create_and_capacity_guard(client, db, admin):
    tour_id = client.post("/admin/tours", json=TOUR, headers=admin).json()["id"]
    start = (date.today() + timedelta(days=5)).isoformat()
    dep = client.post(
        f"/admin/tours/{tour_id}/departures",
        json={"start_date": start, "price_vnd": 1_500_000, "capacity": 10},
        headers=admin,
    ).json()
    assert dep["seats_left"] == 10

    from app.models import Departure

    d = db.get(Departure, dep["id"])
    d.seats_booked = 4
    db.commit()
    r = client.patch(f"/admin/departures/{dep['id']}", json={"capacity": 3}, headers=admin)
    assert r.status_code == 409
    r = client.patch(f"/admin/departures/{dep['id']}", json={"capacity": 4}, headers=admin)
    assert r.json()["seats_left"] == 0


def test_departure_in_past_rejected(client, admin):
    tour_id = client.post("/admin/tours", json=TOUR, headers=admin).json()["id"]
    r = client.post(
        f"/admin/tours/{tour_id}/departures",
        json={"start_date": date.today().isoformat(), "price_vnd": 1, "capacity": 1},
        headers=admin,
    )
    assert r.status_code == 422


def test_customer_cannot_use_admin_api(client, db):
    make_user(db, "khach@example.com")
    customer = login(client, "khach@example.com")
    assert client.post("/admin/tours", json=TOUR, headers=customer).status_code == 403
    assert client.get("/admin/bookings", headers=customer).status_code == 403
