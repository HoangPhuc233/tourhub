"""Test song song trên PostgreSQL thật, qua HTTP. SQLite bỏ qua FOR UPDATE nên không thử được.

Chỉ chạy khi đặt TEST_POSTGRES_URL (database dành riêng cho test: mọi bảng bị xoá).
"""

import os
import socket
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
import uvicorn
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token
from app.db import get_db
from app.main import app
from app.models import Base, Booking, Departure
from tests.conftest import make_user
from tests.test_booking_race import body, make_departure

URL = os.getenv("TEST_POSTGRES_URL")
pytestmark = pytest.mark.skipif(not URL, reason="cần TEST_POSTGRES_URL trỏ tới Postgres")


@pytest.fixture
def server():
    # Cấu hình pool giống app/db.py để test đúng như khi chạy thật.
    engine = create_engine(URL, pool_pre_ping=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override():
        with Session() as session:
            yield session

    app.dependency_overrides[get_db] = override
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=srv.run, daemon=True)
    thread.start()
    while not srv.started:
        assert thread.is_alive(), "server không khởi động được"
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", Session
    srv.should_exit = True
    thread.join(timeout=10)
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def fire(base_url: str, requests: list[tuple[dict, dict]]) -> list[httpx.Response]:
    """Gửi tất cả request cùng lúc, mỗi request một luồng."""
    barrier = threading.Barrier(len(requests))
    limits = httpx.Limits(max_connections=len(requests))
    with httpx.Client(base_url=base_url, timeout=120, limits=limits) as client:

        def send(item):
            headers, payload = item
            barrier.wait()
            return client.post("/bookings", json=payload, headers=headers)

        with ThreadPoolExecutor(max_workers=len(requests)) as pool:
            return list(pool.map(send, requests))


def setup(Session, capacity: int):
    with Session() as db:
        user = make_user(db, "a@tourhub.vn")
        departure = make_departure(db, "tour-1", capacity)
        token = create_access_token(user.id, user.role)
        return departure.id, {"Authorization": f"Bearer {token}"}


def check(Session, departure_id: int, expected: int) -> None:
    with Session() as db:
        assert db.scalar(select(func.count(Booking.id))) == expected
        assert db.get(Departure, departure_id).seats_booked == expected


def test_200_parallel_requests_for_30_seats(server):
    base_url, Session = server
    departure_id, auth = setup(Session, capacity=30)

    started = time.perf_counter()
    responses = fire(base_url, [(auth, body(departure_id))] * 200)

    codes = Counter(r.status_code for r in responses)
    print(f"\n200 requests, 30 seats: {dict(codes)} in {time.perf_counter() - started:.1f}s")
    assert codes == {201: 30, 409: 170}
    check(Session, departure_id, 30)


def test_20_parallel_requests_same_idempotency_key(server):
    base_url, Session = server
    departure_id, auth = setup(Session, capacity=30)
    headers = {**auth, "Idempotency-Key": "double-click"}

    responses = fire(base_url, [(headers, body(departure_id))] * 20)

    codes = Counter(r.status_code for r in responses)
    print(f"\n20 requests, same key: {dict(codes)}")
    assert codes == {201: 20}
    assert len({r.json()["id"] for r in responses}) == 1
    check(Session, departure_id, 1)
