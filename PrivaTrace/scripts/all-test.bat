@echo off
setlocal

set "SCRIPT_DIR=%~dp0"

call "%SCRIPT_DIR%all.bat"
if errorlevel 1 exit /b %ERRORLEVEL%

call "%SCRIPT_DIR%test-live-api.bat" %*
if errorlevel 1 exit /b %ERRORLEVEL%

call "%SCRIPT_DIR%test-ui-e2e.bat"
exit /b %ERRORLEVEL%