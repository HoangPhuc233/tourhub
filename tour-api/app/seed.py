"""Tạo dữ liệu mẫu để review trên /docs. Chạy: python -m app.seed

Tài khoản mẫu khi phát triển:
  admin@tourhub.vn / admin12345
  khach@tourhub.vn / khach12345
Production: tài khoản khách mẫu vẫn tạo (để người xem demo đặt thử); admin chỉ tạo khi có
SEED_ADMIN_PASSWORD, và dùng mật khẩu đó thay cho mật khẩu mẫu.
"""

from datetime import date, timedelta

from sqlalchemy import select

from app.config import get_settings
from app.core.security import hash_password
from app.db import SessionLocal
from app.models import Departure, ItineraryDay, Tour, TourImage, User

USERS = [
    ("admin@tourhub.vn", "admin12345", "Quản trị viên", "admin"),
    ("khach@tourhub.vn", "khach12345", "Nguyễn Văn Khách", "customer"),
]

TOURS = [
    {
        "slug": "da-lat-3n2d",
        "title": "Đà Lạt 3 ngày 2 đêm",
        "summary": "Thành phố ngàn hoa, đồi chè Cầu Đất, hồ Tuyền Lâm.",
        "province": "Lâm Đồng",
        "duration_days": 3,
        "base_price_vnd": 2_490_000,
        "days": ["Đón khách, dạo hồ Xuân Hương", "Đồi chè Cầu Đất, thác Datanla", "Chợ Đà Lạt, về"],
    },
    {
        "slug": "phu-quoc-4n3d",
        "title": "Phú Quốc 4 ngày 3 đêm",
        "summary": "Bãi Sao, cáp treo Hòn Thơm, chợ đêm Dinh Cậu.",
        "province": "Kiên Giang",
        "duration_days": 4,
        "base_price_vnd": 4_990_000,
        "days": ["Bay đến, nhận phòng", "Cáp treo Hòn Thơm", "Lặn ngắm san hô", "Mua sắm, về"],
    },
    {
        "slug": "ha-long-2n1d",
        "title": "Vịnh Hạ Long 2 ngày 1 đêm",
        "summary": "Ngủ đêm trên du thuyền, chèo kayak hang Luồn.",
        "province": "Quảng Ninh",
        "duration_days": 2,
        "base_price_vnd": 3_290_000,
        "days": ["Lên du thuyền, hang Sửng Sốt", "Kayak hang Luồn, về"],
    },
]


def demo_users() -> list[tuple[str, str, str, str]]:
    settings = get_settings()
    if settings.environment != "production":
        return USERS
    users = [u for u in USERS if u[3] != "admin"]
    if settings.seed_admin_password:
        users.append(("admin@tourhub.vn", settings.seed_admin_password, "Quản trị viên", "admin"))
    return users


def demo_departures(price_vnd: int, today: date) -> list[Departure]:
    return [
        Departure(
            start_date=today + timedelta(days=14 * week),
            price_vnd=price_vnd,
            capacity=20,
            seats_booked=0,
        )
        for week in (1, 2, 3)
    ]


def seed() -> None:
    with SessionLocal() as db:
        for email, password, name, role in demo_users():
            if not db.scalar(select(User).where(User.email == email)):
                db.add(
                    User(
                        email=email,
                        password_hash=hash_password(password),
                        full_name=name,
                        role=role,
                    )
                )

        today = date.today()
        for data in TOURS:
            existing = db.scalar(select(Tour).where(Tour.slug == data["slug"]))
            if existing:
                # Bản demo chạy lâu ngày: hết lịch khởi hành thì thêm đợt mới để vẫn đặt thử được.
                if not any(d.start_date > today for d in existing.departures):
                    existing.departures.extend(demo_departures(existing.base_price_vnd, today))
                continue
            tour = Tour(
                slug=data["slug"],
                title=data["title"],
                summary=data["summary"],
                description=data["summary"],
                province=data["province"],
                duration_days=data["duration_days"],
                base_price_vnd=data["base_price_vnd"],
                is_published=True,
            )
            tour.images = [TourImage(url=f"/static/tours/{data['slug']}.jpg", position=0)]
            tour.itinerary = [
                ItineraryDay(day_number=i, title=title) for i, title in enumerate(data["days"], 1)
            ]
            tour.departures = demo_departures(data["base_price_vnd"], today)
            db.add(tour)
        db.commit()
    print("Đã tạo dữ liệu mẫu.")


if __name__ == "__main__":
    seed()
