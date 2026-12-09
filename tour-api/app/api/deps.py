from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.clients.promo import PromoClient, build_promo_client
from app.config import get_settings
from app.core.security import decode_access_token
from app.db import get_db
from app.models import User
from app.services.booking import BookingService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(db: DbSession, token: Annotated[str, Depends(oauth2_scheme)]) -> User:
    user_id = decode_access_token(token)
    user = db.get(User, user_id) if user_id is not None else None
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phiên đăng nhập không hợp lệ hoặc đã hết hạn",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Chỉ admin được dùng")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


def get_promo_client() -> PromoClient:
    return build_promo_client(get_settings())


def get_booking_service(
    db: DbSession, promo: Annotated[PromoClient, Depends(get_promo_client)]
) -> BookingService:
    return BookingService(db, promo)


BookingSvc = Annotated[BookingService, Depends(get_booking_service)]
