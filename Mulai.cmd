@echo off
setlocal
cd /d "%~dp0"
set PYTHONDONTWRITEBYTECODE=1
set MH_OPEN=1
python -c "import flask,cv2,PIL" >nul 2>&1
if errorlevel 1 (
  echo Pasang dependensi sesuai panduan README.md, lalu coba lagi.
  pause
  exit /b 1
)
echo Buka http://127.0.0.1:8765 dan biarkan jendela ini terbuka.
python app.py
if errorlevel 1 pause
