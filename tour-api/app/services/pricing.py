from app.clients.promo import PromoClient, PromoUnavailableError
from app.schemas.pricing import QuoteRequest, QuoteResult


class PricingService:
    def __init__(self, promo_client: PromoClient) -> None:
        self.promo_client = promo_client

    def quote(self, request: QuoteRequest) -> QuoteResult:
        subtotal = request.subtotal_vnd
        if not request.promo_code:
            return QuoteResult(
                subtotal_vnd=subtotal, discount_vnd=0, total_vnd=subtotal, promo_status="none"
            )

        try:
            promo = self.promo_client.quote(request)
        except PromoUnavailableError:
            return QuoteResult(
                subtotal_vnd=subtotal,
                discount_vnd=0,
                total_vnd=subtotal,
                promo_code=request.promo_code,
                promo_status="skipped",
                message="Không kiểm tra được mã lúc này, đơn vẫn đặt với giá gốc",
            )

        if not promo.valid:
            return QuoteResult(
                subtotal_vnd=subtotal,
                discount_vnd=0,
                total_vnd=subtotal,
                promo_code=request.promo_code,
                promo_status="skipped",
                message=promo.reason or "Mã không hợp lệ",
            )

        discount = min(promo.discount_vnd, subtotal)
        return QuoteResult(
            subtotal_vnd=subtotal,
            discount_vnd=discount,
            total_vnd=subtotal - discount,
            promo_code=request.promo_code,
            promo_status="applied",
        )
