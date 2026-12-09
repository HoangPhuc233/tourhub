from datetime import date, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Booking, Departure, ItineraryDay, Tour, TourImage
from tests.conftest import make_user


def add_tour(db, slug="da-lat", published=True, province="Lâm Đồng") -> Tour:
    tour = Tour(
        slug=slug,
        title="Đà Lạt",
        province=province,
        duration_days=3,
        base_price_vnd=2_000_000,
        is_published=published,
    )
    tour.images = [TourImage(url="/a.jpg", position=0)]
    tour.itinerary = [ItineraryDay(day_number=1, title="Ngày 1")]
    tour.departures = [
        Departure(start_date=date.today() + timedelta(days=7), price_vnd=2_000_000, capacity=10),
        Departure(start_date=date.today() - timedelta(days=7), price_vnd=2_000_000, capacity=10),
    ]
    db.add(tour)
    db.commit()
    return tour


def test_list_only_published(client, db):
    add_tour(db, "a")
    add_tour(db, "b", published=False)
    response = client.get("/tours")
    assert [t["slug"] for t in response.json()] == ["a"]
    assert response.json()[0]["cover_image"] == "/a.jpg"


def test_filter_by_province(client, db):
    add_tour(db, "a", province="Lâm Đồng")
    add_tour(db, "b", province="Kiên Giang")
    response = client.get("/tours", params={"province": "Kiên Giang"})
    assert [t["slug"] for t in response.json()] == ["b"]


def test_detail_shows_only_future_departures(client, db):
    add_tour(db, "a")
    body = client.get("/tours/a").json()
    assert len(body["departures"]) == 1
    assert body["departures"][0]["seats_left"] == 10
    assert body["itinerary"][0]["title"] == "Ngày 1"


def test_detail_404_for_unpublished(client, db):
    add_tour(db, "an", published=False)
    assert client.get("/tours/an").status_code == 404


def test_departure_cannot_overbook(db):
    tour = add_tour(db)
    tour.departures[0].seats_booked = 11
    with pytest.raises(IntegrityError):
        db.commit()


def test_booking_total_must_match(db):
    tour = add_tour(db)
    user = make_user(db, "x@example.com")
    db.add(
        Booking(
            code="TH0001",
            user_id=user.id,
            departure_id=tour.departures[0].id,
            travelers=1,
            subtotal_vnd=2_000_000,
            discount_vnd=100_000,
            total_vnd=2_000_000,
            contact_name="X",
            contact_phone="0900000000",
        )
    )
    with pytest.raises(IntegrityError):
        db.commit()
