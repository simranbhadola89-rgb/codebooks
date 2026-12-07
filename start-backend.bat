@echo off
cd /d "%~dp0backend"
echo Installing Python packages (if needed)...
pip install -r requirements.txt
echo.
echo Starting CodeBooks backend on http://localhost:5000
echo (Docker not required — local mode is automatic)
echo.
set JWT_SECRET=dev-only-change-me-in-production
set CODEBOOKS_UNSAFE_LOCAL=1
set APP_TZ=Asia/Kolkata
python app.py
pause
