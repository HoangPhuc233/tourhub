from fastapi import FastAPI

from app.api import admin, auth, health, tours

app = FastAPI(title="TourHub API", version="0.2.0")
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(tours.router)
app.include_router(admin.router)
