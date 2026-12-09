@echo off
chcp 65001 >nul
title TourHub - mo trang review
set "URL=http://localhost:8001/docs"
cd /d "%~dp0tour-api"

if not exist ".venv\Scripts\python.exe" (
    echo Lan dau chay: dang tao moi truong Python...
    python -m venv .venv || (echo Khong tim thay Python. Hay cai Python 3.12. & pause & exit /b 1)
)

set "DATABASE_URL=sqlite:///./dev.db"
echo Dang cap nhat thu vien, database va du lieu mau...
".venv\Scripts\python" -m pip install -q -r requirements-dev.txt
".venv\Scripts\alembic" upgrade head || (echo Loi khi cap nhat database. & pause & exit /b 1)
".venv\Scripts\python" -m app.seed

rem Neu API da chay thi chi mo trinh duyet
curl -s -o nul http://localhost:8001/health && goto open

echo Dang khoi dong TourHub API o cong 8001...
start "TourHub API (dong cua so nay de tat)" cmd /k ".venv\Scripts\python -m uvicorn app.main:app --reload --port 8001"

for /l %%i in (1,1,30) do (
    curl -s -o nul http://localhost:8001/health && goto open
    "%SystemRoot%\System32\timeout.exe" /t 1 /nobreak >nul
)
echo API khong khoi dong duoc. Xem loi trong cua so "TourHub API".
pause
exit /b 1

:open
start "" "%URL%"
