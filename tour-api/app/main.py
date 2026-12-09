from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import admin, auth, bookings, health, tours
from app.observability import setup_observability
from app.services.booking import BookingError

app = FastAPI(title="TourHub API", version="0.4.0")
setup_observability(app, "tourhub")
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(tours.router)
app.include_router(bookings.router)
app.include_router(admin.router)


@app.exception_handler(BookingError)
def booking_error_handler(_: Request, exc: BookingError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
