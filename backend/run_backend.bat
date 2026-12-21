@echo off
title ECS v3 Backend - FastAPI Port 8000
setlocal EnableExtensions
cd /d "%~dp0"

echo [INFO] Kiem tra va giai phong cong 8000 neu co tien trinh cu...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000 " ^| findstr "LISTENING"') do (
    taskkill /F /PID %%a >nul 2>&1
)
ping -n 2 127.0.0.1 >nul

set "VENV_PY=%~dp0.venv\Scripts\python.exe"
if not exist "%VENV_PY%" goto CREATE_VENV
goto START_SERVER

:CREATE_VENV
echo [INFO] Khong thay .venv, dang tu dong tao moi truong ao Python 3.12...
set "PY312="
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY312=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY312 if exist "C:\Python312\python.exe" set "PY312=C:\Python312\python.exe"
if not defined PY312 if exist "%ProgramFiles%\Python312\python.exe" set "PY312=%ProgramFiles%\Python312\python.exe"
if not defined PY312 (
    echo [LOI] May tinh chua cai Python 3.12.
    pause
    exit /b 1
)
"%PY312%" -m venv "%~dp0.venv"
"%VENV_PY%" -m pip install -r "%~dp0requirements.txt"

:START_SERVER
echo [OK] Python 3.12 doc lap - khong xung dot ETAP:
"%VENV_PY%" --version
echo [OK] Dang chay Backend FastAPI tai http://127.0.0.1:8000 ...
"%VENV_PY%" -m uvicorn app.main:app --host 0.0.0.0 --port 8000
echo.
echo [CANH BAO] Backend da dung. Xem thong bao phia tren.
pause
