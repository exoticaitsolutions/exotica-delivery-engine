#!/usr/bin/env bash
# dev.sh — ADE local dev helper (use this if GNU make is not installed).
# Equivalent to the Makefile targets.
#
# Two modes — never mix:
#   ./dev.sh local      → .env + .env.local      (local dev, /tmp/ade-data, debug on)
#   ./dev.sh prod-test  → .env + .env.production (real S3 + prod keys, debug off)
#
# All other commands (down, logs, test, etc.) work for both modes.

set -e

COMPOSE="docker compose -f docker-compose.dev.yml"
CMD="${1:-help}"

case "$CMD" in
  local)
    mkdir -p /tmp/ade-data
    ENV_OVERLAY=.env.local $COMPOSE up -d --build
    echo ""
    echo "LOCAL mode  (.env + .env.local)"
    echo "  meeting-processor   http://localhost:8001/health"
    echo "  requirements-agent  http://localhost:8002/health"
    echo "Next: ./dev.sh logs | ./dev.sh test | ./dev.sh down"
    ;;
  prod-test)
    ENV_OVERLAY=.env.production $COMPOSE up -d --build
    echo ""
    echo "PROD-TEST mode  (.env + .env.production)"
    echo "  Uses real S3 bucket + production API keys."
    echo "  meeting-processor   http://localhost:8001/health"
    echo "  requirements-agent  http://localhost:8002/health"
    echo "Next: ./dev.sh logs | ./dev.sh test | ./dev.sh down"
    ;;
  down)
    $COMPOSE down
    ;;
  restart)
    $COMPOSE restart
    ;;
  logs)
    $COMPOSE logs -f
    ;;
  status)
    $COMPOSE ps
    ;;
  test)
    echo "Running e2e tests..."
    python 05-agents/test_e2e.py
    ;;
  clean)
    $COMPOSE down -v
    rm -rf /tmp/ade-data
    echo "Stopped. Local storage cleared."
    ;;
  help|--help|-h|*)
    echo "Usage: ./dev.sh [command]"
    echo ""
    echo "  local      Start with .env.local  (local dev, no AWS)"
    echo "  prod-test  Start with .env.production  (real S3 + prod keys)"
    echo "  down       Stop all services"
    echo "  restart    Restart without rebuilding"
    echo "  logs       Tail logs from all services"
    echo "  status     Show running containers"
    echo "  test       Run e2e test suite"
    echo "  clean      Stop and wipe /tmp/ade-data"
    ;;
esac
