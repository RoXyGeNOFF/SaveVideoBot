#!/usr/bin/env python3
"""
SaveVideoBot CLI Launcher
Command-line interface for managing SaveVideoBot application.
"""

import os
import sys
import asyncio
import subprocess
import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any
import yaml

# Add app directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "app"))

from app.config import settings
from app.utils.logger import setup_logging, get_logger

# Setup logging
setup_logging()
logger = get_logger(__name__)


class SaveVideoBotCLI:
    """CLI launcher for SaveVideoBot."""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.app_dir = self.project_root / "app"
        self.k8s_dir = self.project_root / "k8s"
        self.helm_dir = self.project_root / "helm"
        
    def run(self):
        """Main CLI entry point."""
        parser = argparse.ArgumentParser(
            description="SaveVideoBot CLI Launcher",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  %(prog)s dev                    # Start development environment
  %(prog)s prod                   # Start production environment
  %(prog)s bot --mode polling     # Start bot in polling mode
  %(prog)s api                    # Start FastAPI server
  %(prog)s worker                 # Start Celery worker
  %(prog)s migrate                # Run database migrations
  %(prog)s k8s deploy             # Deploy to Kubernetes
  %(prog)s status                 # Show system status
  %(prog)s logs --service app     # Show logs
            """
        )
        
        subparsers = parser.add_subparsers(dest='command', help='Available commands')
        
        # Development commands
        self._add_dev_commands(subparsers)
        
        # Production commands
        self._add_prod_commands(subparsers)
        
        # Service commands
        self._add_service_commands(subparsers)
        
        # Database commands
        self._add_db_commands(subparsers)
        
        # Docker commands
        self._add_docker_commands(subparsers)
        
        # Kubernetes commands
        self._add_k8s_commands(subparsers)
        
        # Utility commands
        self._add_utility_commands(subparsers)
        
        args = parser.parse_args()
        
        if not args.command:
            parser.print_help()
            return
        
        try:
            # Execute command
            if hasattr(self, f'cmd_{args.command}'):
                getattr(self, f'cmd_{args.command}')(args)
            else:
                logger.error(f"Unknown command: {args.command}")
                sys.exit(1)
        except KeyboardInterrupt:
            logger.info("Operation cancelled by user")
            sys.exit(0)
        except Exception as e:
            logger.error(f"Command failed: {e}")
            sys.exit(1)
    
    def _add_dev_commands(self, subparsers):
        """Add development commands."""
        dev_parser = subparsers.add_parser('dev', help='Start development environment')
        dev_parser.add_argument('--build', action='store_true', help='Build images before starting')
        dev_parser.add_argument('--logs', action='store_true', help='Show logs after starting')
        
        subparsers.add_parser('test', help='Run tests')
        
        lint_parser = subparsers.add_parser('lint', help='Run linting')
        lint_parser.add_argument('--fix', action='store_true', help='Fix linting issues')
    
    def _add_prod_commands(self, subparsers):
        """Add production commands."""
        prod_parser = subparsers.add_parser('prod', help='Start production environment')
        prod_parser.add_argument('--build', action='store_true', help='Build images before starting')
        prod_parser.add_argument('--scale', type=int, help='Scale services')
        
        subparsers.add_parser('stop', help='Stop all services')
        subparsers.add_parser('restart', help='Restart all services')
    
    def _add_service_commands(self, subparsers):
        """Add service commands."""
        bot_parser = subparsers.add_parser('bot', help='Start Telegram bot')
        bot_parser.add_argument('--mode', choices=['polling', 'webhook'], 
                               default='polling', help='Bot mode')
        bot_parser.add_argument('--debug', action='store_true', help='Enable debug mode')
        
        subparsers.add_parser('api', help='Start FastAPI server')
        
        worker_parser = subparsers.add_parser('worker', help='Start Celery worker')
        worker_parser.add_argument('--queues', default='downloads,cleanup', 
                                  help='Comma-separated list of queues')
        worker_parser.add_argument('--concurrency', type=int, default=4, 
                                  help='Number of worker processes')
        
        subparsers.add_parser('beat', help='Start Celery beat scheduler')
        subparsers.add_parser('flower', help='Start Flower monitoring')
    
    def _add_db_commands(self, subparsers):
        """Add database commands."""
        subparsers.add_parser('migrate', help='Run database migrations')
        subparsers.add_parser('migrate-create', help='Create new migration')
        subparsers.add_parser('db-reset', help='Reset database')
        subparsers.add_parser('db-shell', help='Open database shell')
    
    def _add_docker_commands(self, subparsers):
        """Add Docker commands."""
        build_parser = subparsers.add_parser('build', help='Build Docker images')
        build_parser.add_argument('--target', choices=['dev', 'prod'], 
                                 default='prod', help='Build target')
        build_parser.add_argument('--no-cache', action='store_true', 
                                 help='Build without cache')
        
        subparsers.add_parser('clean', help='Clean Docker resources')
        
        logs_parser = subparsers.add_parser('logs', help='Show Docker logs')
        logs_parser.add_argument('--service', help='Service name to show logs for')
        logs_parser.add_argument('--follow', '-f', action='store_true', 
                                help='Follow log output')
        logs_parser.add_argument('--tail', type=int, default=100, 
                                help='Number of lines to show')
    
    def _add_k8s_commands(self, subparsers):
        """Add Kubernetes commands."""
        k8s_parser = subparsers.add_parser('k8s', help='Kubernetes operations')
        k8s_subparsers = k8s_parser.add_subparsers(dest='k8s_action', 
                                                   help='K8s actions')
        
        k8s_subparsers.add_parser('deploy', help='Deploy to Kubernetes')
        k8s_subparsers.add_parser('delete', help='Delete from Kubernetes')
        k8s_subparsers.add_parser('status', help='Show Kubernetes status')
        k8s_subparsers.add_parser('logs', help='Show Kubernetes logs')
        k8s_subparsers.add_parser('port-forward', help='Port forward services')
        
        helm_parser = subparsers.add_parser('helm', help='Helm operations')
        helm_subparsers = helm_parser.add_subparsers(dest='helm_action', 
                                                     help='Helm actions')
        
        helm_subparsers.add_parser('install', help='Install Helm chart')
        helm_subparsers.add_parser('upgrade', help='Upgrade Helm chart')
        helm_subparsers.add_parser('uninstall', help='Uninstall Helm chart')
        helm_subparsers.add_parser('status', help='Show Helm status')
    
    def _add_utility_commands(self, subparsers):
        """Add utility commands."""
        subparsers.add_parser('status', help='Show system status')
        
        config_parser = subparsers.add_parser('config', help='Configuration management')
        config_subparsers = config_parser.add_subparsers(dest='config_action', 
                                                         help='Config actions')
        
        config_subparsers.add_parser('show', help='Show current configuration')
        config_subparsers.add_parser('validate', help='Validate configuration')
        config_subparsers.add_parser('init', help='Initialize configuration')
        
        admin_parser = subparsers.add_parser('admin', help='Admin operations')
        admin_subparsers = admin_parser.add_subparsers(dest='admin_action', 
                                                       help='Admin actions')
        
        admin_subparsers.add_parser('broadcast', help='Send broadcast message')
        admin_subparsers.add_parser('stats', help='Show admin statistics')
        admin_subparsers.add_parser('cleanup', help='Clean up old files')
    
    # Command implementations
    def cmd_dev(self, args):
        """Start development environment."""
        logger.info("Starting development environment...")
        
        cmd = ["docker-compose", "-f", "docker-compose.dev.yml", "up"]
        if args.build:
            cmd.append("--build")
        if args.logs:
            cmd.append("-d")
        
        self._run_command(cmd)
        
        if args.logs:
            self._run_command(["docker-compose", "-f", "docker-compose.dev.yml", "logs", "-f"])
    
    def cmd_prod(self, args):
        """Start production environment."""
        logger.info("Starting production environment...")
        
        cmd = ["docker-compose", "up", "-d"]
        if args.build:
            cmd.append("--build")
        
        self._run_command(cmd)
        
        if args.scale:
            self._run_command([
                "docker-compose", "up", "-d", "--scale", 
                f"app={args.scale}", f"celery_worker={args.scale}"
            ])
    
    def cmd_stop(self, args):
        """Stop all services."""
        logger.info("Stopping all services...")
        self._run_command(["docker-compose", "down"])
    
    def cmd_restart(self, args):
        """Restart all services."""
        logger.info("Restarting all services...")
        self._run_command(["docker-compose", "restart"])
    
    def cmd_bot(self, args):
        """Start Telegram bot."""
        logger.info(f"Starting Telegram bot in {args.mode} mode...")
        
        env = os.environ.copy()
        env['BOT_MODE'] = args.mode
        if args.debug:
            env['DEBUG'] = 'true'
            env['LOG_LEVEL'] = 'DEBUG'
        
        self._run_command([
            sys.executable, "-m", "app.bot"
        ], env=env)
    
    def cmd_api(self, args):
        """Start FastAPI server."""
        logger.info("Starting FastAPI server...")
        self._run_command([
            sys.executable, "-m", "app.main"
        ])
    
    def cmd_worker(self, args):
        """Start Celery worker."""
        logger.info(f"Starting Celery worker with {args.concurrency} processes...")
        
        cmd = [
            "celery", "-A", "app.celery_app", "worker",
            "--loglevel=info",
            f"--concurrency={args.concurrency}",
            f"--queues={args.queues}"
        ]
        
        self._run_command(cmd)
    
    def cmd_beat(self, args):
        """Start Celery beat scheduler."""
        logger.info("Starting Celery beat scheduler...")
        self._run_command([
            "celery", "-A", "app.celery_app", "beat", "--loglevel=info"
        ])
    
    def cmd_flower(self, args):
        """Start Flower monitoring."""
        logger.info("Starting Flower monitoring...")
        self._run_command([
            "celery", "-A", "app.celery_app", "flower", "--port=5555"
        ])
    
    def cmd_migrate(self, args):
        """Run database migrations."""
        logger.info("Running database migrations...")
        self._run_command(["alembic", "upgrade", "head"])
    
    def cmd_migrate_create(self, args):
        """Create new migration."""
        message = input("Enter migration message: ")
        self._run_command(["alembic", "revision", "--autogenerate", "-m", message])
    
    def cmd_db_reset(self, args):
        """Reset database."""
        logger.info("Resetting database...")
        self._run_command(["alembic", "downgrade", "base"])
        self._run_command(["alembic", "upgrade", "head"])
    
    def cmd_db_shell(self, args):
        """Open database shell."""
        logger.info("Opening database shell...")
        self._run_command(["psql", settings.postgres_url])
    
    def cmd_build(self, args):
        """Build Docker images."""
        logger.info(f"Building Docker images for {args.target}...")
        
        dockerfile = "Dockerfile.dev" if args.target == "dev" else "Dockerfile"
        cmd = ["docker", "build", "-f", dockerfile, "-t", f"savevideobot:{args.target}"]
        
        if args.no_cache:
            cmd.append("--no-cache")
        
        cmd.append(".")
        self._run_command(cmd)
    
    def cmd_clean(self, args):
        """Clean Docker resources."""
        logger.info("Cleaning Docker resources...")
        
        # Stop and remove containers
        self._run_command(["docker-compose", "down", "-v"])
        
        # Remove unused images
        self._run_command(["docker", "image", "prune", "-f"])
        
        # Remove unused volumes
        self._run_command(["docker", "volume", "prune", "-f"])
    
    def cmd_logs(self, args):
        """Show Docker logs."""
        cmd = ["docker-compose", "logs"]
        
        if args.service:
            cmd.append(args.service)
        
        if args.follow:
            cmd.append("-f")
        
        if args.tail:
            cmd.extend(["--tail", str(args.tail)])
        
        self._run_command(cmd)
    
    def cmd_k8s(self, args):
        """Kubernetes operations."""
        if args.k8s_action == "deploy":
            self._k8s_deploy()
        elif args.k8s_action == "delete":
            self._k8s_delete()
        elif args.k8s_action == "status":
            self._k8s_status()
        elif args.k8s_action == "logs":
            self._k8s_logs()
        elif args.k8s_action == "port-forward":
            self._k8s_port_forward()
        else:
            logger.error(f"Unknown k8s action: {args.k8s_action}")
    
    def cmd_helm(self, args):
        """Helm operations."""
        if args.helm_action == "install":
            self._helm_install()
        elif args.helm_action == "upgrade":
            self._helm_upgrade()
        elif args.helm_action == "uninstall":
            self._helm_uninstall()
        elif args.helm_action == "status":
            self._helm_status()
        else:
            logger.error(f"Unknown helm action: {args.helm_action}")
    
    def cmd_status(self, args):
        """Show system status."""
        self._show_status()
    
    def cmd_config(self, args):
        """Configuration management."""
        if args.config_action == "show":
            self._show_config()
        elif args.config_action == "validate":
            self._validate_config()
        elif args.config_action == "init":
            self._init_config()
        else:
            logger.error(f"Unknown config action: {args.config_action}")
    
    def cmd_admin(self, args):
        """Admin operations."""
        if args.admin_action == "broadcast":
            self._admin_broadcast()
        elif args.admin_action == "stats":
            self._admin_stats()
        elif args.admin_action == "cleanup":
            self._admin_cleanup()
        else:
            logger.error(f"Unknown admin action: {args.admin_action}")
    
    def cmd_test(self, args):
        """Run tests."""
        logger.info("Running tests...")
        self._run_command([
            "pytest", "tests/", "-v", "--cov=app", "--cov-report=html"
        ])
    
    def cmd_lint(self, args):
        """Run linting."""
        logger.info("Running linting...")
        
        if args.fix:
            self._run_command(["black", "app/", "tests/"])
            self._run_command(["isort", "app/", "tests/"])
        else:
            self._run_command(["flake8", "app/", "tests/"])
            self._run_command(["black", "--check", "app/", "tests/"])
            self._run_command(["isort", "--check-only", "app/", "tests/"])
    
    # Helper methods
    def _run_command(self, cmd: List[str], env: Optional[Dict[str, str]] = None):
        """Run a command."""
        logger.debug(f"Running command: {' '.join(cmd)}")
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                env=env or os.environ,
                check=True
            )
            return result
        except subprocess.CalledProcessError as e:
            logger.error(f"Command failed with exit code {e.returncode}")
            raise
        except FileNotFoundError as e:
            logger.error(f"Command not found: {e}")
            raise
    
    def _k8s_deploy(self):
        """Deploy to Kubernetes."""
        logger.info("Deploying to Kubernetes...")
        
        manifests = [
            "namespace.yaml",
            "configmap.yaml", 
            "secret.yaml",
            "redis-postgres.yaml",
            "deployment.yaml",
            "service.yaml",
            "ingress.yaml",
            "hpa.yaml",
            "monitoring.yaml"
        ]
        
        for manifest in manifests:
            manifest_path = self.k8s_dir / manifest
            if manifest_path.exists():
                self._run_command(["kubectl", "apply", "-f", str(manifest_path)])
            else:
                logger.warning(f"Manifest not found: {manifest}")
    
    def _k8s_delete(self):
        """Delete from Kubernetes."""
        logger.info("Deleting from Kubernetes...")
        
        manifests = [
            "monitoring.yaml",
            "hpa.yaml", 
            "ingress.yaml",
            "service.yaml",
            "deployment.yaml",
            "redis-postgres.yaml",
            "secret.yaml",
            "configmap.yaml",
            "namespace.yaml"
        ]
        
        for manifest in manifests:
            manifest_path = self.k8s_dir / manifest
            if manifest_path.exists():
                self._run_command(["kubectl", "delete", "-f", str(manifest_path), "--ignore-not-found=true"])
    
    def _k8s_status(self):
        """Show Kubernetes status."""
        logger.info("Kubernetes status:")
        
        self._run_command(["kubectl", "get", "pods", "-n", "savevideobot"])
        self._run_command(["kubectl", "get", "services", "-n", "savevideobot"])
        self._run_command(["kubectl", "get", "ingress", "-n", "savevideobot"])
    
    def _k8s_logs(self):
        """Show Kubernetes logs."""
        self._run_command(["kubectl", "logs", "-f", "deployment/savevideobot-app", "-n", "savevideobot"])
    
    def _k8s_port_forward(self):
        """Port forward services."""
        self._run_command([
            "kubectl", "port-forward", "service/savevideobot-service", 
            "8000:80", "-n", "savevideobot"
        ])
    
    def _helm_install(self):
        """Install Helm chart."""
        logger.info("Installing Helm chart...")
        self._run_command([
            "helm", "install", "savevideobot", str(self.helm_dir / "savevideobot")
        ])
    
    def _helm_upgrade(self):
        """Upgrade Helm chart."""
        logger.info("Upgrading Helm chart...")
        self._run_command([
            "helm", "upgrade", "savevideobot", str(self.helm_dir / "savevideobot")
        ])
    
    def _helm_uninstall(self):
        """Uninstall Helm chart."""
        logger.info("Uninstalling Helm chart...")
        self._run_command(["helm", "uninstall", "savevideobot"])
    
    def _helm_status(self):
        """Show Helm status."""
        self._run_command(["helm", "status", "savevideobot"])
    
    def _show_status(self):
        """Show system status."""
        logger.info("SaveVideoBot System Status")
        logger.info("=" * 50)
        
        # Docker status
        try:
            logger.info("Docker Services:")
            self._run_command(["docker-compose", "ps"])
        except:
            logger.warning("Docker services not running")
        
        # Kubernetes status
        try:
            logger.info("\nKubernetes Status:")
            self._run_command(["kubectl", "get", "pods", "-n", "savevideobot"])
        except:
            logger.warning("Kubernetes not available")
        
        # Configuration
        logger.info(f"\nConfiguration:")
        logger.info(f"Bot Mode: {settings.bot_mode}")
        logger.info(f"Admin IDs: {settings.admin_ids}")
        logger.info(f"Database: {settings.postgres_host}:{settings.postgres_port}")
        logger.info(f"Redis: {settings.redis_host}:{settings.redis_port}")
    
    def _show_config(self):
        """Show current configuration."""
        config = {
            "bot_token": "***" if settings.bot_token else None,
            "admin_ids": settings.admin_ids,
            "bot_mode": settings.bot_mode,
            "postgres_url": settings.postgres_url,
            "redis_url": settings.redis_url,
            "webhook_url": settings.webhook_url,
            "rate_limit_requests": settings.rate_limit_requests,
            "rate_limit_window": settings.rate_limit_window,
            "max_file_size": settings.max_file_size,
            "download_timeout": settings.download_timeout,
            "temp_dir": settings.temp_dir,
            "file_cleanup_interval": settings.file_cleanup_interval,
            "enable_metrics": settings.enable_metrics,
            "log_level": settings.log_level,
            "log_format": settings.log_format
        }
        
        print(json.dumps(config, indent=2, default=str))
    
    def _validate_config(self):
        """Validate configuration."""
        logger.info("Validating configuration...")
        
        try:
            # Test database connection
            import psycopg2
            conn = psycopg2.connect(settings.postgres_url)
            conn.close()
            logger.info("✅ Database connection: OK")
        except Exception as e:
            logger.error(f"❌ Database connection: FAILED - {e}")
        
        try:
            # Test Redis connection
            import redis
            r = redis.from_url(settings.redis_url)
            r.ping()
            logger.info("✅ Redis connection: OK")
        except Exception as e:
            logger.error(f"❌ Redis connection: FAILED - {e}")
        
        # Validate bot token
        if settings.bot_token and len(settings.bot_token) > 10:
            logger.info("✅ Bot token: OK")
        else:
            logger.error("❌ Bot token: INVALID")
        
        # Validate admin IDs
        if settings.admin_ids:
            logger.info(f"✅ Admin IDs: {len(settings.admin_ids)} configured")
        else:
            logger.error("❌ Admin IDs: NOT CONFIGURED")
    
    def _init_config(self):
        """Initialize configuration."""
        logger.info("Initializing configuration...")
        
        env_file = self.project_root / ".env"
        if env_file.exists():
            logger.warning(".env file already exists")
            return
        
        # Copy from example
        example_file = self.project_root / "env.example"
        if example_file.exists():
            import shutil
            shutil.copy(example_file, env_file)
            logger.info("Created .env file from env.example")
            logger.info("Please edit .env file with your configuration")
        else:
            logger.error("env.example file not found")
    
    def _admin_broadcast(self):
        """Send broadcast message."""
        logger.info("Admin broadcast functionality")
        logger.info("Use the Telegram bot admin panel for broadcasting")
        logger.info("Or use the API endpoint: POST /api/admin/broadcast")
    
    def _admin_stats(self):
        """Show admin statistics."""
        logger.info("Admin statistics:")
        logger.info("Use the Telegram bot admin panel for detailed statistics")
        logger.info("Or use the API endpoint: GET /api/stats")
    
    def _admin_cleanup(self):
        """Clean up old files."""
        logger.info("Triggering file cleanup...")
        
        try:
            import requests
            response = requests.post("http://localhost:8000/api/cleanup")
            if response.status_code == 200:
                logger.info("✅ Cleanup triggered successfully")
            else:
                logger.error(f"❌ Cleanup failed: {response.status_code}")
        except Exception as e:
            logger.error(f"❌ Cleanup failed: {e}")


def main():
    """Main entry point."""
    cli = SaveVideoBotCLI()
    cli.run()


if __name__ == "__main__":
    main()
