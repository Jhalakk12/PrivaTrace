@echo off
setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
set "PROJECT_DIR=%SCRIPT_DIR%.."

REM Load .env so Playwright picks up PRIVATRACE_RUN_CHAT_E2E and other vars
for /f "usebackq tokens=1,* delims==" %%A in ("%PROJECT_DIR%\.env") do (
    set "line=%%A"
    if not "!line:~0,1!"=="#" if not "%%A"=="" set "%%A=%%B"
)

REM Verify backend is reachable before launching Playwright
curl -sf --max-time 5 http://127.0.0.1:8001/api/s3/queue >nul 2>nul
if errorlevel 1 (
    echo ERROR: Backend is not reachable at http://127.0.0.1:8001
    echo        Run "scripts\all.bat" first to start the stack.
    exit /b 1
)

pushd "%PROJECT_DIR%\frontend"
call npm run test:e2e -- %*
set "EXIT_CODE=%ERRORLEVEL%"
popd

exit /b %EXIT_CODE%