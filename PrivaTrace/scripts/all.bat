@echo off
setlocal
call "%~dp0compose-up.bat"
exit /b %ERRORLEVEL%