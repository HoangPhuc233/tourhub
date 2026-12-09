from app.clients.promo import PromoClient, PromoUnavailableError
from app.schemas.pricing import QuoteRequest, QuoteResult


class PricingService:
    """Tính giá đơn. Luôn hỏi TourPromo (có ưu đãi tự động như đặt sớm, đi nhóm);
    TourPromo lỗi thì vẫn trả giá gốc để khách đặt được tour."""

    def __init__(self, promo_client: PromoClient) -> None:
        self.promo_client = promo_client

    def quote(self, request: QuoteRequest) -> QuoteResult:
        subtotal = request.subtotal_vnd
        code = request.promo_code
        full_price = {"subtotal_vnd": subtotal, "discount_vnd": 0, "total_vnd": subtotal}

        try:
            promo = self.promo_client.quote(request)
        except PromoUnavailableError:
            if not code:
                return QuoteResult(**full_price, promo_status="none")
            return QuoteResult(
                **full_price,
                promo_code=code,
                promo_status="skipped",
                message="Không kiểm tra được mã lúc này, đơn vẫn đặt với giá gốc",
            )

        if not promo.valid:
            if not code:
                return QuoteResult(**full_price, promo_status="none")
            return QuoteResult(
                **full_price,
                promo_code=code,
                promo_status="skipped",
                message=promo.reason or "Mã không hợp lệ",
            )

        discount = min(promo.discount_vnd, subtotal)
        return QuoteResult(
            subtotal_vnd=subtotal,
            discount_vnd=discount,
            total_vnd=subtotal - discount,
            promo_code=code,
            promo_status="applied",
            campaign_name=promo.campaign_name,
            message=promo.reason,
        )
