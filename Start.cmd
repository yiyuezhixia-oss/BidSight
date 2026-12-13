@echo off
cd /d "%~dp0"
python -c "import fastapi,uvicorn,httpx,cryptography,websockets" || python -m pip install -r requirements.txt
python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8176/api/weights',timeout=2)" 2>nul
if not errorlevel 1 (
  start "" "http://127.0.0.1:8176/"
  exit /b
)
python server.py --open
pause
