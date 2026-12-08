# TourHub (Travel Tour v2)

Bản viết lại của website đặt tour SevenTour (PHP + MySQL, project nhóm) bằng FastAPI + PostgreSQL + React,
thiết kế sẵn để tích hợp hệ thống khuyến mãi TourPromo.

## Cấu trúc
- `tour-api/` — FastAPI, SQLAlchemy 2, Alembic
  - `app/schemas/pricing.py` — hợp đồng giá với TourPromo (tiền là số nguyên VND)
  - `app/clients/promo.py` — `PromoClient`, `NoopPromoClient` (chọn bằng `PROMO_MODE`)
  - `app/services/pricing.py` — tính giá, tự quay về giá gốc khi TourPromo lỗi
- `web/` — React + Vite + TypeScript
- `docker-compose.yml` — Postgres + API

## Chạy
```bash
docker compose up --build          # API tại http://localhost:8000/health
cd web && npm install && npm run dev   # web tại http://localhost:5173
```

Chạy test backend (không cần Postgres):
```bash
cd tour-api
python -m venv .venv && .venv/Scripts/activate   # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
ruff check . && pytest -q
```
