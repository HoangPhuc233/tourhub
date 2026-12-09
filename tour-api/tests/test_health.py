def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_promo_health_disabled_in_noop_mode(client):
    assert client.get("/health/promo").json() == {"status": "ok", "promo": "disabled"}


def test_promo_health_reports_unreachable(client, monkeypatch):
    from app.api import health
    from app.api.deps import get_promo_client
    from app.clients.promo import PromoUnavailableError
    from app.config import Settings
    from app.main import app
    from app.schemas.pricing import PromoQuote

    class Down:
        def quote(self, request):
            raise PromoUnavailableError("down")

    class Up:
        def quote(self, request):
            return PromoQuote(valid=False)

    monkeypatch.setattr(health, "get_settings", lambda: Settings(promo_mode="http"))
    app.dependency_overrides[get_promo_client] = Down
    assert client.get("/health/promo").status_code == 503
    app.dependency_overrides[get_promo_client] = Up
    assert client.get("/health/promo").json() == {"status": "ok", "promo": "ok"}
