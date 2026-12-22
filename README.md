# TourHub (Travel Tour v2)

**English summary.** A tour booking website rebuilt from a PHP/MySQL group project with FastAPI,
PostgreSQL and React. Seats are locked with `SELECT ... FOR UPDATE` to prevent overbooking, retries
with the same `Idempotency-Key` return the same booking, and pricing comes from a separate
promotion service ([TourPromo](https://github.com/HoangPhuc233/tourpromo)) with a fallback to the
base price. Concurrency tests on real PostgreSQL run in CI:
[`test_concurrency_postgres.py`](tour-api/tests/test_concurrency_postgres.py)
(200 parallel requests for 30 seats, and 20 parallel requests with one key).
The rest of this README is in Vietnamese.

**Demo: https://tourhub-8gp0.onrender.com** (gói miễn phí, lần mở đầu chờ khoảng 1 phút) · API: https://tourhub-8gp0.onrender.com/api/docs

Bản viết lại của website đặt tour SevenTour (PHP + MySQL, project nhóm) bằng FastAPI + PostgreSQL + React,
thiết kế sẵn để tích hợp hệ thống khuyến mãi TourPromo.

## Cấu trúc
- `tour-api/` — FastAPI, SQLAlchemy 2, Alembic
  - `app/schemas/pricing.py` — hợp đồng giá với TourPromo (tiền là số nguyên VND)
  - `app/clients/promo.py` — `NoopPromoClient` hoặc `HttpPromoClient` gọi [TourPromo](https://github.com/HoangPhuc233/tourpromo)
    (chọn bằng `PROMO_MODE=noop|http`, timeout 2 giây)
  - `app/services/pricing.py` — luôn hỏi TourPromo (ưu đãi tự động + mã), tự quay về giá gốc khi TourPromo lỗi
- `web/` — React + Vite + TypeScript
- `docker-compose.yml` — Postgres + API

## API hiện có (tuần 3)
- `POST /auth/register`, `POST /auth/login` (JWT), `GET /auth/me`
- `GET /tours`, `GET /tours/{slug}` — chỉ tour đã xuất bản, chỉ lịch khởi hành sắp tới
- `POST /bookings/quote`, `POST /bookings` (header `Idempotency-Key` tuỳ chọn), `GET /bookings`,
  `GET/PATCH /bookings/{id}`, `POST /bookings/{id}/cancel` — chỉ chủ đơn; huỷ đơn trả lại chỗ
- Admin: `/admin/users`, `/admin/tours` (tạo, sửa, xuất bản), `/admin/tours/{id}/departures`,
  `/admin/departures/{id}`, `/admin/bookings`, `/admin/bookings/{id}/confirm`
- Khoá chỗ bằng `SELECT ... FOR UPDATE` trên Postgres (SQLite bỏ qua lệnh khoá này)
- Database: 9 bảng (users, tours, tour_images, itinerary_days, departures, guide_assignments,
  bookings, booking_travelers, tour_reviews), migration `alembic/versions/0001_create_core_tables.py`

## Review nhanh trên Windows
Bấm đúp `mo-review.bat`: cập nhật database SQLite, tạo dữ liệu mẫu (tài khoản mẫu ghi trong
`tour-api/app/seed.py`), chạy TourPromo ở cổng 8100 (nếu có thư mục `../tourpromo`),
chạy API ở cổng 8001, rồi chạy giao diện web ở http://localhost:5173
(nếu máy có Node.js; không có thì mở trang API http://localhost:8001/docs).

Giao diện web: danh sách tour (lọc theo tỉnh), chi tiết tour, đăng ký/đăng nhập, đặt tour
(nhiều hành khách, báo giá trực tiếp, mã giảm giá), đơn của tôi (xem, huỷ).
Trên /docs bấm **Authorize**, nhập email vào ô username để thử các API cần đăng nhập.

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

Test chạy song song (khoá chỗ, gửi trùng) cần Postgres thật, dùng một database **trống để test**
vì test sẽ xoá toàn bộ bảng; không đặt biến thì các test này được bỏ qua. CI luôn chạy chúng.
```bash
TEST_POSTGRES_URL=postgresql+psycopg://user:pass@localhost:5432/tourhub_test pytest -q -s tests/test_concurrency_postgres.py
```

## Deploy
`Dockerfile` ở thư mục gốc build giao diện React và API vào một image (API ở `/api`, giao diện ở `/`).
Chạy thử giống production (cần Docker): `docker compose up --build` rồi mở http://localhost:8000.

Biến môi trường khi deploy:
| Biến | Ý nghĩa |
|---|---|
| `ENVIRONMENT=production` | Bắt buộc khoá riêng; service không chạy nếu còn khoá mặc định |
| `DATABASE_URL` | Postgres (chấp nhận dạng `postgres://...`) |
| `JWT_SECRET` | Chuỗi ngẫu nhiên ≥ 32 ký tự |
| `PROMO_MODE=http`, `PROMO_BASE_URL`, `PROMO_INTERNAL_KEY` | Nối với TourPromo |
| `SEED_ADMIN_PASSWORD` | Không bắt buộc. Có thì tạo tài khoản admin với mật khẩu này |
| `SENTRY_DSN` | Không bắt buộc. Có thì lỗi được gửi về Sentry và báo qua email |

Theo dõi: mỗi request ghi một dòng log JSON (có `request_id`, thời gian xử lý);
`/api/health` trả 503 khi mất kết nối database để nền tảng tự khởi động lại.
