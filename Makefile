# ADE developer commands — run from repo root.
# Requires: Docker Desktop (docker compose v2), Python 3, GNU make.
# No make? Use: ./dev.sh local  or  ./dev.sh prod-test
#
# Two modes — never mix:
#   make local      → .env + .env.local      (local dev, /tmp/ade-data, debug on)
#   make prod-test  → .env + .env.production (real S3 + prod keys, debug off)

.PHONY: local prod-test down restart logs status test clean help

## local      — start with .env.local  (local dev, /tmp/ade-data, no AWS needed)
local:
	@mkdir -p /tmp/ade-data
	ENV_OVERLAY=.env.local docker compose -f docker-compose.dev.yml up -d --build
	@echo ""
	@echo "LOCAL mode  (.env + .env.local)"
	@echo "  meeting-processor    http://localhost:8001/health"
	@echo "  requirements-agent   http://localhost:8002/health"
	@echo "  architecture-agent   http://localhost:8003/health"
	@echo "  devops-brain         http://localhost:8004/health"
	@echo "  documents-agent      http://localhost:8005/health"
	@echo "Next: make logs | make test | make down"

## prod-test  — start with .env.production (real S3 + prod keys — verify before ECS deploy)
prod-test:
	ENV_OVERLAY=.env.production docker compose -f docker-compose.dev.yml up -d --build
	@echo ""
	@echo "PROD-TEST mode  (.env + .env.production)"
	@echo "  Uses real S3 bucket + production API keys."
	@echo "  meeting-processor    http://localhost:8001/health"
	@echo "  requirements-agent   http://localhost:8002/health"
	@echo "  architecture-agent   http://localhost:8003/health"
	@echo "  devops-brain         http://localhost:8004/health"
	@echo "  documents-agent      http://localhost:8005/health"
	@echo "Next: make logs | make test | make down"

## down       — stop all services (works after both local and prod-test)
down:
	docker compose -f docker-compose.dev.yml down

## restart    — restart without rebuilding (picks up .env file changes)
restart:
	docker compose -f docker-compose.dev.yml restart

## logs       — tail logs from all services (Ctrl+C to exit)
logs:
	docker compose -f docker-compose.dev.yml logs -f

## status     — show running containers and health state
status:
	docker compose -f docker-compose.dev.yml ps

## test       — run e2e test suite (services must be running)
test:
	@echo "Running e2e tests..."
	python 05-agents/test_e2e.py

## clean      — stop services and wipe /tmp/ade-data
clean:
	docker compose -f docker-compose.dev.yml down -v
	rm -rf /tmp/ade-data
	@echo "Stopped. Local storage cleared."

## help       — show this help
help:
	@grep -E '^## ' Makefile | sed 's/^## /  /'
