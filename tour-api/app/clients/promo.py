"""Client gọi TourPromo. PROMO_MODE=noop khi chưa có TourPromo, =http để gọi service thật."""

from typing import Protocol

import httpx

from app.config import Settings
from app.schemas.pricing import PromoQuote, QuoteRequest, RedeemRequest, RedeemResult


class PromoUnavailableError(Exception):
    """TourPromo không trả lời kịp hoặc lỗi. Bên gọi phải bỏ qua khuyến mãi và giữ giá gốc."""


class PromoRejectedError(Exception):
    """TourPromo từ chối áp mã (ví dụ vừa hết lượt giữa lúc báo giá và lúc đặt)."""


class PromoClient(Protocol):
    def quote(self, request: QuoteRequest) -> PromoQuote: ...

    def redeem(self, request: RedeemRequest) -> RedeemResult: ...

    def release(self, redemption_id: str) -> None: ...


class NoopPromoClient:
    """Dùng khi chưa có TourPromo: không có ưu đãi nào."""

    def quote(self, request: QuoteRequest) -> PromoQuote:
        return PromoQuote(valid=False, reason="Hệ thống khuyến mãi chưa được bật")

    def redeem(self, request: RedeemRequest) -> RedeemResult:
        raise PromoUnavailableError("Hệ thống khuyến mãi chưa được bật")

    def release(self, redemption_id: str) -> None:
        return None


class HttpPromoClient:
    """Gọi TourPromo qua HTTP. Timeout ngắn: khuyến mãi lỗi không được làm hỏng việc đặt tour."""

    def __init__(
        self,
        base_url: str,
        internal_key: str,
        timeout: float = 2.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._http = httpx.Client(
            base_url=base_url,
            timeout=timeout,
            headers={"X-Internal-Key": internal_key},
            transport=transport,
        )

    def _post(self, path: str, body: dict | None = None) -> httpx.Response:
        try:
            response = self._http.post(path, json=body)
        except httpx.HTTPError as exc:
            raise PromoUnavailableError(f"Không gọi được TourPromo: {exc}") from exc
        if response.status_code >= 500 or response.status_code in (401, 403):
            raise PromoUnavailableError(f"TourPromo trả lỗi {response.status_code}")
        return response

    def quote(self, request: QuoteRequest) -> PromoQuote:
        response = self._post("/internal/quote", request.model_dump(mode="json"))
        if response.status_code != 200:
            raise PromoUnavailableError(f"TourPromo trả lỗi {response.status_code}")
        return PromoQuote.model_validate(response.json())

    def redeem(self, request: RedeemRequest) -> RedeemResult:
        response = self._post("/internal/redeem", request.model_dump(mode="json"))
        if response.status_code == 409:
            raise PromoRejectedError(response.json().get("detail", "Không áp được mã"))
        if response.status_code != 200:
            raise PromoUnavailableError(f"TourPromo trả lỗi {response.status_code}")
        return RedeemResult.model_validate(response.json())

    def release(self, redemption_id: str) -> None:
        response = self._post(f"/internal/redemptions/{redemption_id}/release")
        if response.status_code not in (204, 404):
            raise PromoUnavailableError(f"TourPromo trả lỗi {response.status_code}")


def build_promo_client(settings: Settings) -> PromoClient:
    if settings.promo_mode == "http":
        return HttpPromoClient(
            settings.promo_base_url, settings.promo_internal_key, settings.promo_timeout_seconds
        )
    return NoopPromoClient()
