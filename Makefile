# =============================================================================
# road-resilience — Makefile
# Usage:  make <target>
# Targets are grouped by execution environment (local / VPS / GPU / all).
# =============================================================================

.DEFAULT_GOAL := help
SHELL         := bash
PYTHON        := python
PIP           := pip
RR            := $(PYTHON) -m src.cli

# ── Colours ───────────────────────────────────────────────────────────────────
BOLD  := \033[1m
GREEN := \033[32m
CYAN  := \033[36m
RESET := \033[0m

.PHONY: help
help:
	@echo ""
	@echo "$(BOLD)road-resilience — Available Commands$(RESET)"
	@echo "──────────────────────────────────────────────────────────────────"
	@echo "$(CYAN)Setup$(RESET)"
	@echo "  make install          Install all Python dependencies (dev mode)"
	@echo "  make install-gpu      Install with CUDA 12.1 torch extras"
	@echo "  make setup-pre-commit Install pre-commit hooks"
	@echo "  make env              Copy .env.example → .env (first time only)"
	@echo ""
	@echo "$(CYAN)Data Pipeline$(RESET)"
	@echo "  make download         Stage 1 — ingest all raw data sources"
	@echo "  make preprocess       Stage 2 — tile, mask, augment"
	@echo "  make train            Stage 3 — train SegFormer-B2 (needs GPU)"
	@echo "  make predict          Stage 4 — inference on Bengaluru scenes"
	@echo "  make postprocess      Stage 5 — binarise, skeletonise, MST heal"
	@echo "  make graph            Stage 6 — build + weight + validate graph"
	@echo "  make analyse          Stage 7 — centrality, simulation, export"
	@echo "  make pipeline         Run stages 1-7 end-to-end"
	@echo ""
	@echo "$(CYAN)Development$(RESET)"
	@echo "  make dev-api          Run FastAPI backend (hot-reload)"
	@echo "  make dev-frontend     Run Vite + React frontend (hot-reload)"
	@echo "  make dev-streamlit    Run Streamlit dashboard (fallback)"
	@echo "  make dev              Run API + frontend concurrently"
	@echo ""
	@echo "$(CYAN)Quality$(RESET)"
	@echo "  make lint             Run ruff + mypy"
	@echo "  make format           Auto-format with black + isort"
	@echo "  make test             Run pytest with coverage"
	@echo "  make test-unit        Unit tests only"
	@echo "  make test-integration Integration tests only"
	@echo ""
	@echo "$(CYAN)Deploy$(RESET)"
	@echo "  make serve            Start production API (gunicorn)"
	@echo "  make docker-up        docker compose up -d (full stack)"
	@echo "  make docker-down      docker compose down"
	@echo "  make docker-build     Build all Docker images"
	@echo "  make docker-logs      Tail all container logs"
	@echo ""
	@echo "$(CYAN)Utilities$(RESET)"
	@echo "  make clean            Remove __pycache__, .pytest_cache, etc."
	@echo "  make clean-data       Remove processed/ (keeps raw/)"
	@echo "  make manifest         Print data manifest summary"
	@echo "──────────────────────────────────────────────────────────────────"

# ── Setup ────────────────────────────────────────────────────────────────────
.PHONY: install
install:
	$(PIP) install -e ".[dev]"
	@echo "$(GREEN)✓ Dependencies installed$(RESET)"

.PHONY: install-gpu
install-gpu:
	$(PIP) install -e ".[dev,gpu]" --index-url https://download.pytorch.org/whl/cu121

.PHONY: setup-pre-commit
setup-pre-commit:
	pre-commit install
	@echo "$(GREEN)✓ Pre-commit hooks installed$(RESET)"

.PHONY: env
env:
	@if [ ! -f .env ]; then cp .env.example .env; echo "$(GREEN)✓ .env created — fill in your secrets$(RESET)"; \
	else echo "$(CYAN)! .env already exists — skipped$(RESET)"; fi

# ── Data Pipeline Stages ──────────────────────────────────────────────────────
.PHONY: download
download:
	@echo "$(BOLD)Stage 1 — Data Ingestion$(RESET)"
	$(RR) pipeline run --stage 1

.PHONY: preprocess
preprocess:
	@echo "$(BOLD)Stage 2 — Preprocessing$(RESET)"
	$(RR) pipeline run --stage 2

.PHONY: train
train:
	@echo "$(BOLD)Stage 3 — Model Training (GPU)$(RESET)"
	$(RR) pipeline run --stage 3

.PHONY: predict
predict:
	@echo "$(BOLD)Stage 4 — Inference$(RESET)"
	$(RR) pipeline run --stage 4

.PHONY: postprocess
postprocess:
	@echo "$(BOLD)Stage 5 — Post-processing$(RESET)"
	$(RR) pipeline run --stage 5

.PHONY: graph
graph:
	@echo "$(BOLD)Stage 6 — Graph Construction$(RESET)"
	$(RR) pipeline run --stage 6

.PHONY: analyse
analyse:
	@echo "$(BOLD)Stage 7 — Analysis & Export$(RESET)"
	$(RR) pipeline run --stage 7

.PHONY: pipeline
pipeline:
	@echo "$(BOLD)Running full pipeline (stages 1-7)$(RESET)"
	$(RR) pipeline run --all

# ── Development ───────────────────────────────────────────────────────────────
.PHONY: dev-api
dev-api:
	.venv/bin/uvicorn src.api.main:app --host 0.0.0.0 --port 8001 --reload --reload-exclude "data/*" --reload-exclude "logs/*"

.PHONY: dev-frontend
dev-frontend:
	cd frontend && npm run dev

.PHONY: dev-streamlit
dev-streamlit:
	streamlit run src/dashboard/app.py --server.port 8501

.PHONY: dev
dev:
	@make -j2 dev-api dev-frontend

# ── Quality ──────────────────────────────────────────────────────────────────
.PHONY: lint
lint:
	ruff check src/ tests/
	mypy src/

.PHONY: format
format:
	black src/ tests/
	isort src/ tests/
	ruff check --fix src/ tests/

.PHONY: test
test:
	pytest tests/ -v

.PHONY: test-unit
test-unit:
	pytest tests/unit/ -v

.PHONY: test-integration
test-integration:
	pytest tests/integration/ -v

# ── Production ────────────────────────────────────────────────────────────────
.PHONY: serve
serve:
	gunicorn src.api.main:app -w 4 -k uvicorn.workers.UvicornWorker \
	  --bind 0.0.0.0:8000 --access-logfile logs/api_access.log \
	  --error-logfile logs/api_error.log

.PHONY: docker-up
docker-up:
	docker compose up -d
	@echo "$(GREEN)✓ Stack running$(RESET)"

.PHONY: docker-down
docker-down:
	docker compose down

.PHONY: docker-build
docker-build:
	docker compose build

.PHONY: docker-logs
docker-logs:
	docker compose logs -f

# ── Utilities ─────────────────────────────────────────────────────────────────
.PHONY: clean
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete
	@echo "$(GREEN)✓ Cleaned$(RESET)"

.PHONY: clean-data
clean-data:
	@echo "$(BOLD)WARNING: This will delete all processed data. Raw data is safe.$(RESET)"
	@read -p "Continue? [y/N]: " ans && [ "$$ans" = "y" ] || exit 0
	rm -rf data/processed/*
	@echo "$(GREEN)✓ Processed data cleared$(RESET)"

.PHONY: manifest
manifest:
	$(RR) data manifest
