import importlib

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Settings


def test_database_url_gets_psycopg_driver():
    assert Settings(database_url="postgres://u:p@h:5432/db").database_url == (
        "postgresql+psycopg://u:p@h:5432/db"
    )
    assert Settings(database_url="postgresql://u:p@h/db").database_url.startswith(
        "postgresql+psycopg://"
    )
    assert Settings(database_url="sqlite:///./x.db").database_url == "sqlite:///./x.db"


def test_production_refuses_dev_secrets():
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        Settings(environment="production")
    with pytest.raises(ValidationError, match="PROMO_INTERNAL_KEY"):
        Settings(environment="production", jwt_secret="x" * 40, promo_mode="http")
    ok = Settings(
        environment="production",
        jwt_secret="x" * 40,
        promo_internal_key="k" * 20,
        promo_mode="http",
    )
    assert ok.environment == "production"


def test_production_seed_has_no_default_admin(monkeypatch):
    from app import seed
    from app.config import get_settings

    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET", "x" * 40)
    get_settings.cache_clear()
    try:
        assert [u[3] for u in seed.demo_users()] == ["customer"]
        monkeypatch.setenv("SEED_ADMIN_PASSWORD", "mat-khau-rieng-dai")
        get_settings.cache_clear()
        admin = [u for u in seed.demo_users() if u[3] == "admin"][0]
        assert admin[1] == "mat-khau-rieng-dai"
    finally:
        get_settings.cache_clear()


def test_serve_mounts_api_and_spa(tmp_path, monkeypatch, client):
    (tmp_path / "index.html").write_text("<div id=root></div>")
    monkeypatch.setenv("STATIC_DIR", str(tmp_path))
    import app.serve as serve

    serve = importlib.reload(serve)
    web = TestClient(serve.app)
    assert web.get("/api/health").json()["status"] == "ok"
    assert "root" in web.get("/").text
    assert "root" in web.get("/tours/da-lat-3n2d").text  # route React, trả index.html
    assert "X-Request-ID" in web.get("/api/health").headers
