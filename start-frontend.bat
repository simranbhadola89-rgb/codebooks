@echo off
cd /d "%~dp0"
echo Installing npm packages (if needed)...
call npm install
echo.
echo Starting CodeBooks frontend...
echo Open http://localhost:5173 in your browser
echo.
call npm run dev
pause
