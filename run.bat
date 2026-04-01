@echo off
echo ==========================================
echo   HealthAI - Starting Setup
echo ==========================================

echo [1/3] Installing Python packages...
pip install -r requirements.txt
if errorlevel 1 (echo ERROR: pip install failed & pause & exit)

echo [2/3] Checking .env file...
if not exist .env (
    echo ERROR: .env file not found!
    echo Please edit .env and set your MySQL password.
    pause & exit
)

echo [3/3] Starting Flask server...
echo.
echo  App running at: http://localhost:5000
echo  Press CTRL+C to stop
echo.
python app.py
pause
