from contextlib import nullcontext
from datetime import date, timedelta

from sqlalchemy import select

from app import seed as seed_module
from app.models import Departure


def test_seed_is_idempotent_and_renews_expired_departures(db, monkeypatch):
    monkeypatch.setattr(seed_module, "SessionLocal", lambda: nullcontext(db))
    seed_module.seed()
    seed_module.seed()
    departures = db.scalars(select(Departure)).all()
    assert len(departures) == 9  # 3 tour x 3 đợt, chạy lại không nhân đôi

    for i, d in enumerate(departures):
        d.start_date = date.today() - timedelta(days=100 + i)
    db.commit()
    seed_module.seed()
    db.expire_all()
    upcoming = [d for d in db.scalars(select(Departure)) if d.start_date > date.today()]
    assert len(upcoming) == 9
