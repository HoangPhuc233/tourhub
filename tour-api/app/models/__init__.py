"""Import mọi model ở đây để Alembic thấy đủ bảng trong Base.metadata."""

from app.models.base import Base
from app.models.booking import Booking, BookingTraveler
from app.models.review import TourReview
from app.models.tour import Departure, GuideAssignment, ItineraryDay, Tour, TourImage
from app.models.user import User

__all__ = [
    "Base",
    "Booking",
    "BookingTraveler",
    "Departure",
    "GuideAssignment",
    "ItineraryDay",
    "Tour",
    "TourImage",
    "TourReview",
    "User",
]
