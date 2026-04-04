@echo off
setlocal
call "%~dp0compose-up.bat" backend
exit /b %ERRORLEVEL%