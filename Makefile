# SaveVideoBot Makefile

.PHONY: help install dev test lint format clean docker-build docker-run k8s-deploy k8s-clean

# Default target
help:
	@echo "SaveVideoBot - Available commands:"
	@echo ""
	@echo "CLI Launcher:"
	@echo "  cli         - Show CLI help"
	@echo "  cli-install - Install CLI dependencies"
	@echo ""
	@echo "Development:"
	@echo "  install     - Install dependencies"
	@echo "  dev         - Start development environment"
	@echo "  test        - Run tests"
	@echo "  lint        - Run linting"
	@echo "  format      - Format code"
	@echo "  clean       - Clean temporary files"
	@echo ""
	@echo "Docker:"
	@echo "  docker-build - Build Docker image"
	@echo "  docker-run   - Run with Docker Compose"
	@echo "  docker-dev   - Run development environment"
	@echo ""
	@echo "Kubernetes:"
	@echo "  k8s-deploy  - Deploy to Kubernetes"
	@echo "  k8s-clean   - Clean Kubernetes resources"
	@echo ""
	@echo "Database:"
	@echo "  db-migrate  - Run database migrations"
	@echo "  db-reset    - Reset database"

# CLI Launcher
cli:
	@echo "SaveVideoBot CLI Launcher"
	@echo "Usage: ./svb <command> [options]"
	@echo ""
	@echo "Quick commands:"
	@echo "  ./svb dev         - Start development"
	@echo "  ./svb prod        - Start production"
	@echo "  ./svb status      - Show status"
	@echo "  ./svb logs        - Show logs"
	@echo ""
	@echo "For full help: ./svb help"
	@echo "For Python CLI: python3 savevideobot.py --help"

cli-install:
	pip install -r requirements-cli.txt
	chmod +x savevideobot.py svb

# Development
install:
	pip install -r requirements.txt

dev:
	docker-compose -f docker-compose.dev.yml up --build

test:
	pytest tests/ -v --cov=app --cov-report=html --cov-report=term

lint:
	flake8 app/ tests/
	black --check app/ tests/
	isort --check-only app/ tests/

format:
	black app/ tests/
	isort app/ tests/

clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf build/
	rm -rf dist/
	rm -rf .coverage
	rm -rf htmlcov/
	rm -rf .pytest_cache/

# Docker
docker-build:
	docker build -t savevideobot .

docker-run:
	docker-compose up --build

docker-dev:
	docker-compose -f docker-compose.dev.yml up --build

# Database
db-migrate:
	alembic upgrade head

db-reset:
	alembic downgrade base
	alembic upgrade head

db-create-migration:
	@read -p "Enter migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"

db-show-migrations:
	alembic history --verbose

# Kubernetes
k8s-deploy:
	kubectl apply -f k8s/namespace.yaml
	kubectl apply -f k8s/configmap.yaml
	kubectl apply -f k8s/secret.yaml
	kubectl apply -f k8s/redis-postgres.yaml
	kubectl apply -f k8s/deployment.yaml
	kubectl apply -f k8s/service.yaml
	kubectl apply -f k8s/ingress.yaml
	kubectl apply -f k8s/hpa.yaml
	kubectl apply -f k8s/monitoring.yaml

k8s-clean:
	kubectl delete -f k8s/monitoring.yaml
	kubectl delete -f k8s/hpa.yaml
	kubectl delete -f k8s/ingress.yaml
	kubectl delete -f k8s/service.yaml
	kubectl delete -f k8s/deployment.yaml
	kubectl delete -f k8s/redis-postgres.yaml
	kubectl delete -f k8s/secret.yaml
	kubectl delete -f k8s/configmap.yaml
	kubectl delete -f k8s/namespace.yaml

# Monitoring
logs:
	docker-compose logs -f app

logs-worker:
	docker-compose logs -f celery_worker

logs-db:
	docker-compose logs -f db

# Utilities
setup-secrets:
	@echo "Setting up Kubernetes secrets..."
	@read -p "Enter BOT_TOKEN: " bot_token; \
	read -p "Enter ADMIN_ID: " admin_id; \
	read -p "Enter POSTGRES_PASSWORD: " postgres_password; \
	read -p "Enter WEBHOOK_SECRET: " webhook_secret; \
	kubectl create secret generic savevideobot-secrets \
		--from-literal=BOT_TOKEN=$$bot_token \
		--from-literal=ADMIN_ID=$$admin_id \
		--from-literal=POSTGRES_PASSWORD=$$postgres_password \
		--from-literal=WEBHOOK_SECRET=$$webhook_secret \
		--from-literal=POSTGRES_URL=postgresql://user:$$postgres_password@postgres-service:5432/botdb \
		--from-literal=REDIS_URL=redis://redis-service:6379/0 \
		--namespace=savevideobot

status:
	@echo "=== Docker Compose Status ==="
	docker-compose ps
	@echo ""
	@echo "=== Kubernetes Pods ==="
	kubectl get pods -n savevideobot
	@echo ""
	@echo "=== Kubernetes Services ==="
	kubectl get services -n savevideobot
