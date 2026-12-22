from collections.abc import AsyncIterator

import anyio
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

POOL_SIZE = 5
MAX_OVERFLOW = 10


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite"):  # SQLite không nhận tham số pool
        return create_engine(url, pool_pre_ping=True)
    return create_engine(url, pool_pre_ping=True, pool_size=POOL_SIZE, max_overflow=MAX_OVERFLOW)


engine = make_engine(get_settings().database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# Mỗi request giữ kết nối qua nhiều lượt chạy trong threadpool (xác thực, xử lý, trả kết quả).
# Nếu số request vượt số kết nối, các thread có thể đứng chờ kết nối mà request đang giữ kết nối
# lại chờ thread: kẹt 30 giây rồi trả 500. Vì vậy cho request xếp hàng trước khi nhận session.
_session_slots = anyio.Semaphore(POOL_SIZE + MAX_OVERFLOW)


async def get_db() -> AsyncIterator[Session]:
    async with _session_slots:
        session = SessionLocal()
        try:
            yield session
        finally:
            # Huỷ request giữa chừng vẫn phải trả kết nối.
            with anyio.CancelScope(shield=True):
                await run_in_threadpool(session.close)
