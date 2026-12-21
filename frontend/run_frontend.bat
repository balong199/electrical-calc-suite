@echo off
title ECS v3 Frontend - Next.js Port 3000
setlocal EnableExtensions
cd /d "%~dp0"

echo [INFO] Kiem tra va giai phong cong 3000 neu co tien trinh cu...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":3000 " ^| findstr "LISTENING"') do (
    taskkill /F /PID %%a >nul 2>&1
)
ping -n 2 127.0.0.1 >nul

if not exist "%~dp0node_modules" goto INSTALL_NPM
goto START_NEXT

:INSTALL_NPM
echo [INFO] Dang cai dat thu vien Frontend bang npm install...
call npm install

:START_NEXT
echo [OK] Dang chay Next.js Frontend tai http://localhost:3000 ...
call npm run dev -- --port 3000 -H 0.0.0.0
echo.
echo [CANH BAO] Frontend da dung. Xem thong bao phia tren.
pause
