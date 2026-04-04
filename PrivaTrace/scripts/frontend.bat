@echo off
setlocal
call "%~dp0compose-up.bat" frontend
exit /b %ERRORLEVEL%