"""HttpPromoClient với TourPromo giả (httpx.MockTransport), không cần chạy service thật."""

import httpx
import pytest

from app.clients.promo import HttpPromoClient, PromoRejectedError, PromoUnavailableError
from app.schemas.pricing import QuoteRequest, RedeemRequest

QUOTE = QuoteRequest(
    user_id=1, tour_id=2, departure_id=3, travelers=2, subtotal_vnd=4_000_000, promo_code="SALE15"
)
REDEEM = RedeemRequest(
    booking_id=9,
    user_id=1,
    tour_id=2,
    travelers=2,
    subtotal_vnd=4_000_000,
    promo_code="SALE15",
    idempotency_key="booking-TH12345678",
)


def client_with(handler) -> HttpPromoClient:
    return HttpPromoClient("http://promo", "secret", transport=httpx.MockTransport(handler))


def test_quote_sends_key_and_parses_answer():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["key"] = request.headers["X-Internal-Key"]
        seen["path"] = request.url.path
        return httpx.Response(
            200,
            json={
                "valid": True,
                "discount_vnd": 600_000,
                "reason": None,
                "campaign_name": "SALE15",
            },
        )

    result = client_with(handler).quote(QUOTE)
    assert result.discount_vnd == 600_000
    assert seen == {"key": "secret", "path": "/internal/quote"}


@pytest.mark.parametrize("status", [500, 503, 401])
def test_server_errors_mean_unavailable(status):
    client = client_with(lambda r: httpx.Response(status, json={}))
    with pytest.raises(PromoUnavailableError):
        client.quote(QUOTE)


def test_timeout_means_unavailable():
    def handler(request):
        raise httpx.ReadTimeout("chậm quá", request=request)

    with pytest.raises(PromoUnavailableError):
        client_with(handler).quote(QUOTE)


def test_redeem_rejected():
    client = client_with(lambda r: httpx.Response(409, json={"detail": "Mã đã hết lượt sử dụng"}))
    with pytest.raises(PromoRejectedError, match="hết lượt"):
        client.redeem(REDEEM)


def test_redeem_ok_and_release():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/internal/redeem":
            return httpx.Response(200, json={"redemption_id": "abc", "discount_vnd": 600_000})
        assert request.url.path == "/internal/redemptions/abc/release"
        return httpx.Response(204)

    client = client_with(handler)
    assert client.redeem(REDEEM).redemption_id == "abc"
    client.release("abc")
