@echo off
REM SaveVideoBot CLI Launcher for Windows
REM Simplified command-line interface for SaveVideoBot

setlocal enabledelayedexpansion

REM Project root
set "PROJECT_ROOT=%~dp0"

REM Function to print colored output
:print_status
echo [INFO] %~1
goto :eof

:print_warning
echo [WARN] %~1
goto :eof

:print_error
echo [ERROR] %~1
goto :eof

:print_header
echo === %~1 ===
goto :eof

REM Function to check if command exists
:command_exists
where %1 >nul 2>&1
if %errorlevel% equ 0 (
    exit /b 0
) else (
    exit /b 1
)

REM Function to show help
:show_help
echo SaveVideoBot Quick Launcher
echo.
echo Usage: %0 ^<command^> [options]
echo.
echo Development Commands:
echo   dev                 Start development environment
echo   dev-build           Start development environment with build
echo   test                Run tests
echo   lint                Run linting
echo   lint-fix            Fix linting issues
echo.
echo Production Commands:
echo   prod                Start production environment
echo   prod-build          Start production environment with build
echo   stop                Stop all services
echo   restart             Restart all services
echo.
echo Service Commands:
echo   bot                 Start Telegram bot (polling mode)
echo   bot-webhook         Start Telegram bot (webhook mode)
echo   api                 Start FastAPI server
echo   worker              Start Celery worker
echo   beat                Start Celery beat scheduler
echo   flower              Start Flower monitoring
echo.
echo Database Commands:
echo   migrate             Run database migrations
echo   migrate-create      Create new migration
echo   db-reset            Reset database
echo   db-shell            Open database shell
echo.
echo Docker Commands:
echo   build               Build Docker images
echo   build-dev           Build development Docker images
echo   clean               Clean Docker resources
echo   logs [service]      Show Docker logs
echo   logs-f [service]    Follow Docker logs
echo.
echo Kubernetes Commands:
echo   k8s-deploy          Deploy to Kubernetes
echo   k8s-delete          Delete from Kubernetes
echo   k8s-status          Show Kubernetes status
echo   k8s-logs            Show Kubernetes logs
echo   k8s-port-forward    Port forward services
echo.
echo Helm Commands:
echo   helm-install        Install Helm chart
echo   helm-upgrade        Upgrade Helm chart
echo   helm-uninstall      Uninstall Helm chart
echo   helm-status         Show Helm status
echo.
echo Utility Commands:
echo   status              Show system status
echo   config              Show configuration
echo   config-validate     Validate configuration
echo   config-init         Initialize configuration
echo   admin-stats         Show admin statistics
echo   admin-cleanup       Trigger file cleanup
echo.
echo Examples:
echo   %0 dev              # Start development environment
echo   %0 bot              # Start bot in polling mode
echo   %0 logs app         # Show app logs
echo   %0 k8s-deploy       # Deploy to Kubernetes
echo   %0 status           # Show system status
goto :eof

REM Function to run Python CLI
:run_python_cli
cd /d "%PROJECT_ROOT%"
python savevideobot.py %*
goto :eof

REM Main command dispatcher
if "%1"=="" goto :show_help
if "%1"=="help" goto :show_help
if "%1"=="-h" goto :show_help
if "%1"=="--help" goto :show_help

REM Development commands
if "%1"=="dev" (
    call :print_header "Starting Development Environment"
    call :run_python_cli dev
    goto :eof
)

if "%1"=="dev-build" (
    call :print_header "Starting Development Environment (with build)"
    call :run_python_cli dev --build
    goto :eof
)

if "%1"=="test" (
    call :print_header "Running Tests"
    call :run_python_cli test
    goto :eof
)

if "%1"=="lint" (
    call :print_header "Running Linting"
    call :run_python_cli lint
    goto :eof
)

if "%1"=="lint-fix" (
    call :print_header "Fixing Linting Issues"
    call :run_python_cli lint --fix
    goto :eof
)

REM Production commands
if "%1"=="prod" (
    call :print_header "Starting Production Environment"
    call :run_python_cli prod
    goto :eof
)

if "%1"=="prod-build" (
    call :print_header "Starting Production Environment (with build)"
    call :run_python_cli prod --build
    goto :eof
)

if "%1"=="stop" (
    call :print_header "Stopping All Services"
    call :run_python_cli stop
    goto :eof
)

if "%1"=="restart" (
    call :print_header "Restarting All Services"
    call :run_python_cli restart
    goto :eof
)

REM Service commands
if "%1"=="bot" (
    call :print_header "Starting Telegram Bot (Polling)"
    call :run_python_cli bot --mode polling
    goto :eof
)

if "%1"=="bot-webhook" (
    call :print_header "Starting Telegram Bot (Webhook)"
    call :run_python_cli bot --mode webhook
    goto :eof
)

if "%1"=="api" (
    call :print_header "Starting FastAPI Server"
    call :run_python_cli api
    goto :eof
)

if "%1"=="worker" (
    call :print_header "Starting Celery Worker"
    call :run_python_cli worker
    goto :eof
)

if "%1"=="beat" (
    call :print_header "Starting Celery Beat Scheduler"
    call :run_python_cli beat
    goto :eof
)

if "%1"=="flower" (
    call :print_header "Starting Flower Monitoring"
    call :run_python_cli flower
    goto :eof
)

REM Database commands
if "%1"=="migrate" (
    call :print_header "Running Database Migrations"
    call :run_python_cli migrate
    goto :eof
)

if "%1"=="migrate-create" (
    call :print_header "Creating New Migration"
    call :run_python_cli migrate-create
    goto :eof
)

if "%1"=="db-reset" (
    call :print_header "Resetting Database"
    call :print_warning "This will delete all data!"
    set /p "confirm=Are you sure? (y/N): "
    if /i "!confirm!"=="y" (
        call :run_python_cli db-reset
    ) else (
        call :print_status "Operation cancelled"
    )
    goto :eof
)

if "%1"=="db-shell" (
    call :print_header "Opening Database Shell"
    call :run_python_cli db-shell
    goto :eof
)

REM Docker commands
if "%1"=="build" (
    call :print_header "Building Docker Images"
    call :run_python_cli build
    goto :eof
)

if "%1"=="build-dev" (
    call :print_header "Building Development Docker Images"
    call :run_python_cli build --target dev
    goto :eof
)

if "%1"=="clean" (
    call :print_header "Cleaning Docker Resources"
    call :print_warning "This will remove all containers, images, and volumes!"
    set /p "confirm=Are you sure? (y/N): "
    if /i "!confirm!"=="y" (
        call :run_python_cli clean
    ) else (
        call :print_status "Operation cancelled"
    )
    goto :eof
)

if "%1"=="logs" (
    call :print_header "Showing Docker Logs"
    if "%2"=="" (
        call :run_python_cli logs
    ) else (
        call :run_python_cli logs --service %2
    )
    goto :eof
)

if "%1"=="logs-f" (
    call :print_header "Following Docker Logs"
    if "%2"=="" (
        call :run_python_cli logs --follow
    ) else (
        call :run_python_cli logs --service %2 --follow
    )
    goto :eof
)

REM Kubernetes commands
if "%1"=="k8s-deploy" (
    call :print_header "Deploying to Kubernetes"
    call :run_python_cli k8s deploy
    goto :eof
)

if "%1"=="k8s-delete" (
    call :print_header "Deleting from Kubernetes"
    call :print_warning "This will delete all Kubernetes resources!"
    set /p "confirm=Are you sure? (y/N): "
    if /i "!confirm!"=="y" (
        call :run_python_cli k8s delete
    ) else (
        call :print_status "Operation cancelled"
    )
    goto :eof
)

if "%1"=="k8s-status" (
    call :print_header "Kubernetes Status"
    call :run_python_cli k8s status
    goto :eof
)

if "%1"=="k8s-logs" (
    call :print_header "Kubernetes Logs"
    call :run_python_cli k8s logs
    goto :eof
)

if "%1"=="k8s-port-forward" (
    call :print_header "Port Forwarding Services"
    call :run_python_cli k8s port-forward
    goto :eof
)

REM Helm commands
if "%1"=="helm-install" (
    call :print_header "Installing Helm Chart"
    call :run_python_cli helm install
    goto :eof
)

if "%1"=="helm-upgrade" (
    call :print_header "Upgrading Helm Chart"
    call :run_python_cli helm upgrade
    goto :eof
)

if "%1"=="helm-uninstall" (
    call :print_header "Uninstalling Helm Chart"
    call :print_warning "This will uninstall the Helm chart!"
    set /p "confirm=Are you sure? (y/N): "
    if /i "!confirm!"=="y" (
        call :run_python_cli helm uninstall
    ) else (
        call :print_status "Operation cancelled"
    )
    goto :eof
)

if "%1"=="helm-status" (
    call :print_header "Helm Status"
    call :run_python_cli helm status
    goto :eof
)

REM Utility commands
if "%1"=="status" (
    call :print_header "System Status"
    call :run_python_cli status
    goto :eof
)

if "%1"=="config" (
    call :print_header "Configuration"
    call :run_python_cli config show
    goto :eof
)

if "%1"=="config-validate" (
    call :print_header "Validating Configuration"
    call :run_python_cli config validate
    goto :eof
)

if "%1"=="config-init" (
    call :print_header "Initializing Configuration"
    call :run_python_cli config init
    goto :eof
)

if "%1"=="admin-stats" (
    call :print_header "Admin Statistics"
    call :run_python_cli admin stats
    goto :eof
)

if "%1"=="admin-cleanup" (
    call :print_header "Triggering File Cleanup"
    call :run_python_cli admin cleanup
    goto :eof
)

REM Unknown command
call :print_error "Unknown command: %1"
echo.
call :show_help
exit /b 1
