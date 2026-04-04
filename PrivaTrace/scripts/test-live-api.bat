@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
set "PROJECT_DIR=%SCRIPT_DIR%.."
set "VENV_PYTHON=%PROJECT_DIR%\..\.venv\Scripts\python.exe"

if exist "%VENV_PYTHON%" goto :run_tests

where.exe python >nul 2>nul && (
    set "VENV_PYTHON=python"
    goto :run_tests
)

echo No Python interpreter was found. Expected "%PROJECT_DIR%\..\.venv\Scripts\python.exe" or a python command on PATH.
exit /b 1

:run_tests
pushd "%PROJECT_DIR%"
call "%VENV_PYTHON%" tests\run_live_api_tests.py %*
set "EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %EXIT_CODE%