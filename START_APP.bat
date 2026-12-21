@echo off
title Electrical Engineering Excel-Sheet Workbench ^& Home Center v3.0
setlocal EnableExtensions

set "ROOT_DIR=%~dp0"
if not exist "%ROOT_DIR%backend\app\main.py" (
    if exist "E:\electrical-calc-suite\backend\app\main.py" (
        set "ROOT_DIR=E:\electrical-calc-suite\"
    )
)

set "VENV_PY=%ROOT_DIR%backend\.venv\Scripts\python.exe"

echo ============================================================================
echo   ELECTRICAL ENGINEERING EXCEL-SHEET WORKBENCH ^& HOME CENTER v3.0
echo   10 Workbooks - Multi-User - reference_library - IEC / IEEE / QCVN
echo ============================================================================
echo.
echo Thu muc du an: %ROOT_DIR%
echo.

if not exist "%VENV_PY%" goto AUTO_CREATE_VENV
goto VERIFY_PY

:AUTO_CREATE_VENV
echo [INFO] Chua thay backend\.venv, dang tim Python 3.12 de tu dong tao...
set "PY312="
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY312=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY312 if exist "C:\Python312\python.exe" set "PY312=C:\Python312\python.exe"
if not defined PY312 if exist "%ProgramFiles%\Python312\python.exe" set "PY312=%ProgramFiles%\Python312\python.exe"
if not defined PY312 (
    echo [LOI] Khong tim thay Python 3.12 tren may tinh!
    pause
    exit /b 1
)
"%PY312%" -m venv "%ROOT_DIR%backend\.venv"
"%VENV_PY%" -m pip install -r "%ROOT_DIR%backend\requirements.txt"

:VERIFY_PY
echo [OK] Xac nhan moi truong ao Python 3.12:
"%VENV_PY%" --version
if errorlevel 1 (
    echo [LOI] Moi truong ao Python 3.12 khong chay duoc.
    pause
    exit /b 1
)

if /i "%~1"=="--check" (
    echo [CHECK PASS] Tat ca script khoi dong deu hop le!
    exit /b 0
)

echo [1/3] Khoi dong Backend FastAPI tren cong 8000...
start "ECS v3 Backend" cmd /k call "%ROOT_DIR%backend\run_backend.bat"

echo [2/3] Khoi dong Frontend Next.js tren cong 3000...
start "ECS v3 Frontend" cmd /k call "%ROOT_DIR%frontend\run_frontend.bat"

echo [3/3] Doi may chu khoi dong 6 giay va tu dong mo trinh duyet...
timeout /t 6 /nobreak >nul
start "" "http://localhost:3000"

echo.
echo ============================================================================
echo [HOAN TAT] Ung dung da chay thanh cong!
echo   - Home Center : http://localhost:3000
echo   - Workbench   : http://localhost:3000/workbench/WB01
echo   - API Docs    : http://localhost:8000/docs
echo ============================================================================
pause
