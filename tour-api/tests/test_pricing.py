import pytest
from pydantic import ValidationError

from app.clients.promo import (
    HttpPromoClient,
    NoopPromoClient,
    PromoUnavailableError,
    build_promo_client,
)
from app.config import Settings
from app.schemas.pricing import PromoQuote, QuoteRequest, QuoteResult
from app.services.pricing import PricingService


def make_request(promo_code: str | None = "SUMMER", subtotal: int = 5_000_000) -> QuoteRequest:
    return QuoteRequest(
        user_id=1,
        tour_id=10,
        departure_id=100,
        travelers=2,
        subtotal_vnd=subtotal,
        promo_code=promo_code,
    )


class FakePromoClient:
    def __init__(self, quote: PromoQuote | None = None, fail: bool = False) -> None:
        self._quote = quote
        self._fail = fail

    def quote(self, request):
        if self._fail:
            raise PromoUnavailableError("timeout")
        return self._quote

    def redeem(self, request):
        raise NotImplementedError

    def release(self, redemption_id):
        return None


def test_no_code_keeps_price():
    result = PricingService(NoopPromoClient()).quote(make_request(promo_code=None))
    assert result.promo_status == "none"
    assert result.total_vnd == 5_000_000


def test_noop_client_skips_code():
    result = PricingService(NoopPromoClient()).quote(make_request())
    assert result.promo_status == "skipped"
    assert result.discount_vnd == 0
    assert result.total_vnd == 5_000_000


def test_valid_code_applies_discount():
    client = FakePromoClient(PromoQuote(valid=True, discount_vnd=500_000))
    result = PricingService(client).quote(make_request())
    assert result.promo_status == "applied"
    assert result.total_vnd == 4_500_000


def test_discount_never_exceeds_subtotal():
    client = FakePromoClient(PromoQuote(valid=True, discount_vnd=9_000_000))
    result = PricingService(client).quote(make_request())
    assert result.discount_vnd == 5_000_000
    assert result.total_vnd == 0


def test_promo_down_falls_back_to_full_price():
    result = PricingService(FakePromoClient(fail=True)).quote(make_request())
    assert result.promo_status == "skipped"
    assert result.total_vnd == 5_000_000
    assert result.message


def test_invalid_code_reports_reason():
    client = FakePromoClient(PromoQuote(valid=False, reason="Mã đã hết hạn"))
    result = PricingService(client).quote(make_request())
    assert result.promo_status == "skipped"
    assert result.message == "Mã đã hết hạn"


def test_quote_result_rejects_wrong_total():
    with pytest.raises(ValidationError):
        QuoteResult(subtotal_vnd=100, discount_vnd=10, total_vnd=100, promo_status="applied")


def test_travelers_must_be_positive():
    with pytest.raises(ValidationError):
        QuoteRequest(user_id=1, tour_id=1, departure_id=1, travelers=0, subtotal_vnd=0)


def test_build_promo_client_modes():
    assert isinstance(build_promo_client(Settings(promo_mode="noop")), NoopPromoClient)
    assert isinstance(build_promo_client(Settings(promo_mode="http")), HttpPromoClient)


def test_auto_offer_applies_without_code():
    client = FakePromoClient(PromoQuote(valid=True, discount_vnd=300_000, campaign_name="Đặt sớm"))
    result = PricingService(client).quote(make_request(promo_code=None))
    assert result.promo_status == "applied"
    assert result.campaign_name == "Đặt sớm"
    assert result.total_vnd == 4_700_000


def test_promo_down_without_code_is_silent():
    result = PricingService(FakePromoClient(fail=True)).quote(make_request(promo_code=None))
    assert result.promo_status == "none"
    assert result.message is None
