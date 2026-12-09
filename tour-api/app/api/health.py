from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_promo_client
from app.clients.promo import PromoClient, PromoUnavailableError
from app.config import get_settings
from app.db import get_db
from app.schemas.pricing import QuoteRequest

router = APIRouter(tags=["health"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("/health")
def health(db: DbSession, response: Response) -> dict[str, str]:
    # Nền tảng cloud gọi đường này định kỳ; 503 báo cho nó biết service đang hỏng để khởi động lại.
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        response.status_code = 503
        return {"status": "error", "database": "unreachable"}
    return {"status": "ok", "database": "ok"}


@router.get("/health/promo")
def promo_health(
    promo: Annotated[PromoClient, Depends(get_promo_client)], response: Response
) -> dict[str, str]:
    """Kiểm tra TourHub gọi được TourPromo không (đúng địa chỉ, đúng khoá).

    Tách khỏi /health: TourPromo hỏng thì khách vẫn đặt tour được với giá gốc,
    nên nền tảng không được vì thế mà khởi động lại TourHub.
    """
    if get_settings().promo_mode == "noop":
        return {"status": "ok", "promo": "disabled"}
    try:
        # Báo giá thử, không ghi gì vào database của TourPromo.
        promo.quote(QuoteRequest(user_id=0, tour_id=0, departure_id=0, travelers=1, subtotal_vnd=0))
    except PromoUnavailableError:
        response.status_code = 503
        return {"status": "error", "promo": "unreachable"}
    return {"status": "ok", "promo": "ok"}
