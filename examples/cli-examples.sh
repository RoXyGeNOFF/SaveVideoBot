#!/bin/bash
# SaveVideoBot CLI Examples
# Примеры использования CLI launcher

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${BLUE}=== SaveVideoBot CLI Examples ===${NC}"
echo

# Check if CLI is available
if [ ! -f "./svb" ]; then
    echo -e "${YELLOW}CLI not found. Please run: make cli-install${NC}"
    exit 1
fi

echo -e "${GREEN}1. Development Workflow${NC}"
echo "   ./svb config-init          # Initialize configuration"
echo "   ./svb config-validate      # Validate configuration"
echo "   ./svb dev                  # Start development environment"
echo "   ./svb test                 # Run tests"
echo "   ./svb lint                 # Check code quality"
echo

echo -e "${GREEN}2. Production Deployment${NC}"
echo "   ./svb build                # Build production images"
echo "   ./svb prod                 # Start production environment"
echo "   ./svb status               # Check system status"
echo "   ./svb logs app             # Monitor application logs"
echo

echo -e "${GREEN}3. Service Management${NC}"
echo "   ./svb bot                  # Start bot in polling mode"
echo "   ./svb bot-webhook          # Start bot in webhook mode"
echo "   ./svb api                  # Start FastAPI server"
echo "   ./svb worker               # Start Celery worker"
echo "   ./svb flower               # Start Flower monitoring"
echo

echo -e "${GREEN}4. Database Operations${NC}"
echo "   ./svb migrate              # Apply database migrations"
echo "   ./svb migrate-create       # Create new migration"
echo "   ./svb db-reset             # Reset database (DANGER!)"
echo "   ./svb db-shell             # Open database shell"
echo

echo -e "${GREEN}5. Docker Operations${NC}"
echo "   ./svb build                # Build Docker images"
echo "   ./svb build-dev            # Build development images"
echo "   ./svb clean                # Clean Docker resources"
echo "   ./svb logs                 # Show all logs"
echo "   ./svb logs app             # Show app logs"
echo "   ./svb logs-f worker        # Follow worker logs"
echo

echo -e "${GREEN}6. Kubernetes Operations${NC}"
echo "   ./svb k8s-deploy           # Deploy to Kubernetes"
echo "   ./svb k8s-status           # Check Kubernetes status"
echo "   ./svb k8s-logs             # Show Kubernetes logs"
echo "   ./svb k8s-port-forward     # Port forward services"
echo "   ./svb k8s-delete           # Delete from Kubernetes"
echo

echo -e "${GREEN}7. Helm Operations${NC}"
echo "   ./svb helm-install         # Install Helm chart"
echo "   ./svb helm-upgrade         # Upgrade Helm chart"
echo "   ./svb helm-status          # Check Helm status"
echo "   ./svb helm-uninstall       # Uninstall Helm chart"
echo

echo -e "${GREEN}8. Administration${NC}"
echo "   ./svb status               # Show system status"
echo "   ./svb config               # Show configuration"
echo "   ./svb config-validate      # Validate configuration"
echo "   ./svb admin-stats          # Show admin statistics"
echo "   ./svb admin-cleanup        # Trigger file cleanup"
echo

echo -e "${GREEN}9. Monitoring & Debugging${NC}"
echo "   ./svb logs-f app           # Follow application logs"
echo "   ./svb logs-f worker        # Follow worker logs"
echo "   ./svb logs-f db            # Follow database logs"
echo "   ./svb status               # Check overall status"
echo "   ./svb k8s-status           # Check Kubernetes status"
echo

echo -e "${GREEN}10. Common Workflows${NC}"
echo
echo -e "${YELLOW}Development Setup:${NC}"
echo "   ./svb config-init"
echo "   ./svb config-validate"
echo "   ./svb dev"
echo
echo -e "${YELLOW}Production Deployment:${NC}"
echo "   ./svb build"
echo "   ./svb prod"
echo "   ./svb status"
echo
echo -e "${YELLOW}Kubernetes Deployment:${NC}"
echo "   ./svb build"
echo "   ./svb k8s-deploy"
echo "   ./svb k8s-status"
echo
echo -e "${YELLOW}Database Migration:${NC}"
echo "   ./svb migrate-create"
echo "   ./svb migrate"
echo
echo -e "${YELLOW}System Maintenance:${NC}"
echo "   ./svb admin-cleanup"
echo "   ./svb clean"
echo "   ./svb restart"
echo

echo -e "${BLUE}=== Advanced Usage ===${NC}"
echo
echo -e "${GREEN}Python CLI (Full Features):${NC}"
echo "   python3 savevideobot.py <command> [options]"
echo
echo -e "${GREEN}Examples:${NC}"
echo "   python3 savevideobot.py dev --build --logs"
echo "   python3 savevideobot.py bot --mode webhook --debug"
echo "   python3 savevideobot.py worker --concurrency 8 --queues downloads"
echo "   python3 savevideobot.py build --target dev --no-cache"
echo "   python3 savevideobot.py logs --service app --follow --tail 50"
echo

echo -e "${GREEN}Configuration:${NC}"
echo "   Edit svb-config.yaml for CLI settings"
echo "   Use environment variables to override defaults"
echo "   SVB_BOT_MODE=webhook ./svb dev"
echo

echo -e "${GREEN}Aliases (add to ~/.bashrc):${NC}"
echo "   alias svb='./svb'"
echo "   alias svb-dev='./svb dev'"
echo "   alias svb-prod='./svb prod'"
echo "   alias svb-logs='./svb logs'"
echo "   alias svb-status='./svb status'"
echo

echo -e "${BLUE}=== Help & Documentation ===${NC}"
echo
echo "   ./svb help                 # Show CLI help"
echo "   python3 savevideobot.py --help  # Show Python CLI help"
echo "   cat CLI_USAGE.md          # Detailed CLI documentation"
echo "   cat README.md             # Main project documentation"
echo "   cat ADMIN_SETUP.md        # Admin functions documentation"
echo

echo -e "${GREEN}Ready to use SaveVideoBot CLI! 🚀${NC}"
