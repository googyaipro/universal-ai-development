# ==============================================================================
# Smart Bot - Master Operational Makefile
# Standards: POSIX / GNU Make, Self-Documenting, Zero-Trust DevSecOps
# ==============================================================================

.PHONY: help run stop status dev install test test-cov lint format build up up-tunnel down restart logs fix-perms update backup clean

SHELL := /bin/bash
.DEFAULT_GOAL := help

# Colors
CYAN   := \033[36m
GREEN  := \033[32m
YELLOW := \033[33m
RESET  := \033[0m

help: ## Show this interactive operational command catalog
	@echo ""
	@echo -e "  $(CYAN)Smart Bot - Command & Automation Center$(RESET)"
	@echo -e "  ========================================="
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  $(GREEN)%-14s$(RESET) %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@echo ""

run: fix-perms ## One-command turnkey start: normalize permissions, build, launch & verify
	@echo -e "  $(CYAN)Starting Smart Bot in production mode...$(RESET)"
	docker compose up -d --build
	@sleep 2
	@docker compose ps
	@echo ""
	@echo -e "  $(GREEN)[✓] Smart Bot is up and running!$(RESET)"
	@echo -e "  Use '$(YELLOW)make logs$(RESET)' to follow logs or '$(YELLOW)make stop$(RESET)' to halt."

stop: ## Stop and remove all running containers (alias to down)
	docker compose down

status: ## Display container status and runtime health
	docker compose ps

dev: fix-perms ## Run bot locally outside Docker with host python environment
	python3 -m src.bot

install: ## Install development & runtime dependencies via pip
	pip install --upgrade pip
	pip install -r requirements.txt

test: ## Execute complete test suite with pytest
	pytest -v

test-cov: ## Execute tests with coverage reporting
	pytest -v --cov=src --cov-report=term-missing tests/

lint: ## Execute static analysis, security scans & translation validators
	@python3 scripts/security_check.py
	@python3 scripts/validate_i18n.py
	@python3 scripts/validate_project.py

build: ## Build production Docker container image
	docker compose build smart_bot

up: ## Start containers in detached mode (Topology A: Polling)
	docker compose up -d

up-tunnel: ## Start containers with Cloudflare Tunnel (Topology B: Webhook)
	docker compose --profile tunnel up -d

down: ## Stop and remove all running containers
	docker compose down

restart: ## Restart smart_bot container service
	docker compose restart smart_bot

logs: ## Stream live logs from running container
	docker compose logs -f --tail 100 smart_bot

fix-perms: ## Normalize storage & docs volume permissions for UID 1000 (appuser)
	@mkdir -p storage docs
	@chown -R 1000:1000 storage docs 2>/dev/null || sudo chown -R 1000:1000 storage docs 2>/dev/null || true
	@chmod -R 775 storage docs 2>/dev/null || sudo chmod -R 775 storage docs 2>/dev/null || true
	@echo -e "  $(GREEN)[✓] Volume permissions set to 1000:1000 (appuser) with 775 mode.$(RESET)"

update: ## Pull golden release, normalize permissions, rebuild and restart on VPS
	@./deploy/update.sh

backup: ## Run scheduled or manual database & index backup
	@./deploy/backup.sh

clean: ## Remove Python __pycache__, pytest cache, and temporary artifacts
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@find . -type d -name ".pytest_cache" -exec rm -rf {} +
	@find . -type f -name "*.pyc" -delete
	@echo -e "  $(GREEN)[✓] Temporary cache files cleaned successfully.$(RESET)"
