# Makefile for RAG System Docker Management (WSL Compatible)

.PHONY: help build up down restart logs health test clean purge ps rebuild

help: ## Show this help message
	@echo "RAG System - Docker Management (WSL)"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

build: ## Build all Docker images
	docker compose build

up: ## Start all services
	docker compose up -d
	@echo ""
	@echo "✓ Services starting..."
	@echo "Run 'make logs' to view logs"
	@echo "Run 'make health' to check status"

down: ## Stop all services
	docker compose down

restart: ## Restart all services
	docker compose restart

logs: ## View logs from all services
	docker compose logs -f

logs-orchestrator: ## View orchestrator logs
	docker compose logs -f orchestrator

logs-k8s: ## View kubernetes retriever logs
	docker compose logs -f kubernetes-retriever

logs-github: ## View github retriever logs
	docker compose logs -f github-retriever

logs-llm: ## View LLM service logs
	docker compose logs -f llm-service

health: ## Check health of all services
	@curl -s http://localhost:5000/health | python3 -m json.tool || echo "Services not ready yet"

test: ## Run test client
	python3 test_client.py

clean: ## Stop services and remove containers
	docker compose down

purge: ## Remove everything including volumes (WARNING: deletes caches!)
	docker compose down -v
	@echo ""
	@echo "⚠️  All volumes deleted. Models and caches will be rebuilt on next start."

ps: ## Show running containers
	docker compose ps

rebuild: down build up ## Rebuild and restart all services

rebuild-orchestrator: ## Rebuild only orchestrator
	docker compose up -d --build orchestrator

rebuild-k8s: ## Rebuild only kubernetes retriever
	docker compose up -d --build kubernetes-retriever

rebuild-github: ## Rebuild only github retriever
	docker compose up -d --build github-retriever

rebuild-llm: ## Rebuild only LLM service
	docker compose up -d --build llm-service
