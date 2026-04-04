@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
set "PROJECT_DIR=%SCRIPT_DIR%.."
set "SERVICE=%~1"

pushd "%PROJECT_DIR%"

call :detect_engine
if errorlevel 1 goto :cleanup

call :detect_compose
if errorlevel 1 goto :cleanup

set "DOCKER_BUILDKIT=0"
set "COMPOSE_DOCKER_CLI_BUILD=0"
set "BUILDX_NO_DEFAULT_BUILDER=1"

if defined SERVICE (
    echo Using %ENGINE% with %COMPOSE_LABEL% for %SERVICE%.
    call %COMPOSE_CMD% up -d --build %SERVICE%
) else (
    echo Using %ENGINE% with %COMPOSE_LABEL% for the full stack.
    call %COMPOSE_CMD% up -d --build
)

set "EXIT_CODE=%ERRORLEVEL%"

goto :cleanup

:detect_engine
set "ENGINE="
where.exe docker >nul 2>nul && set "ENGINE=docker"
if not defined ENGINE where.exe docker-compose >nul 2>nul && set "ENGINE=docker"
if not defined ENGINE where.exe podman >nul 2>nul && set "ENGINE=podman"
if defined ENGINE exit /b 0

echo Neither Docker nor Podman is installed or available on PATH.
exit /b 1

:detect_compose
set "COMPOSE_CMD="
set "COMPOSE_LABEL="

if /I "%ENGINE%"=="docker" (
    docker compose version >nul 2>nul && (
        set "COMPOSE_CMD=docker compose"
        set "COMPOSE_LABEL=docker compose"
    )
)

if not defined COMPOSE_CMD where.exe docker-compose >nul 2>nul && (
    set "COMPOSE_CMD=docker-compose"
    set "COMPOSE_LABEL=docker-compose"
)

if /I "%ENGINE%"=="podman" if not defined COMPOSE_CMD podman compose version >nul 2>nul && (
    set "COMPOSE_CMD=podman compose"
    set "COMPOSE_LABEL=podman compose"
)

if defined COMPOSE_CMD exit /b 0

echo No compatible compose command was found for %ENGINE%.
exit /b 1

:cleanup
if not defined EXIT_CODE set "EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %EXIT_CODE%