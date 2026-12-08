"""Client gọi TourPromo. Tuần 1 chỉ có NoopPromoClient; HttpPromoClient làm ở giai đoạn tích hợp."""

from typing import Protocol

from app.config import Settings
from app.schemas.pricing import PromoQuote, QuoteRequest, RedeemRequest, RedeemResult


class PromoUnavailableError(Exception):
    """TourPromo không trả lời kịp hoặc lỗi. Bên gọi phải bỏ qua mã và giữ giá gốc."""


class PromoClient(Protocol):
    def quote(self, request: QuoteRequest) -> PromoQuote: ...

    def redeem(self, request: RedeemRequest) -> RedeemResult: ...

    def release(self, redemption_id: str) -> None: ...


class NoopPromoClient:
    """Dùng khi chưa có TourPromo: mọi mã đều không áp dụng được."""

    def quote(self, request: QuoteRequest) -> PromoQuote:
        return PromoQuote(valid=False, reason="Hệ thống khuyến mãi chưa được bật")

    def redeem(self, request: RedeemRequest) -> RedeemResult:
        raise PromoUnavailableError("Hệ thống khuyến mãi chưa được bật")

    def release(self, redemption_id: str) -> None:
        return None


def build_promo_client(settings: Settings) -> PromoClient:
    if settings.promo_mode == "noop":
        return NoopPromoClient()
    raise NotImplementedError("PROMO_MODE=http sẽ có khi tích hợp TourPromo; hiện hãy dùng noop")
