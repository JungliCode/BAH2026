# Road Resilience — ISRO BAH 2026
### India's First Satellite-to-Resilience Road Network Analysis Pipeline

> **Multi-temporal Sentinel-2 + SegFormer-B2 + NetworkX + Bhuvan DEM →  
> Interactive road resilience dashboard for Bengaluru disaster management**

[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61dafb)](https://react.dev)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

---

## What This Does

This system extracts road networks from satellite imagery, builds a topological graph, and quantifies how resilient Bengaluru's road infrastructure is to flooding, disaster, or targeted disruption — all using free, open-source Indian satellite data.

**Pipeline: Satellite → Segmentation → Skeleton → Graph → Resilience Score → Dashboard**

---

## Architecture

```
road-resilience/
├── src/                        ← Python source
│   ├── config/                 ← Pydantic settings, typed paths, constants
│   ├── ingestion/              ← Sentinel-2, OSM, DeepGlobe, DEM downloaders
│   ├── preprocessing/          ← Tiling, mask generation, augmentation
│   ├── models/                 ← SegFormer-B2, losses, metrics, trainer
│   ├── postprocessing/         ← Binarise → skeletonise → MST heal → vectorise
│   ├── graph/                  ← Build → weight (DEM flood) → validate → serialise
│   ├── analysis/               ← Centrality, Fiedler, simulation, gatekeeper
│   ├── api/                    ← FastAPI REST + WebSocket
│   ├── dashboard/              ← Streamlit fallback
│   ├── pipeline/               ← Stage orchestrators (01–07)
│   ├── services/               ← GraphService singleton
│   ├── workers/                ← Celery tasks + beat
│   └── utils/                  ← Logger, geo_utils, viz_utils
├── frontend/                   ← React + Vite + react-leaflet + recharts
├── deploy/                     ← Dockerfiles, Nginx, systemd, scripts
├── tests/                      ← Pytest (unit + integration + e2e)
├── notebooks/                  ← Jupyter exploration (not production)
├── checkpoints/                ← Model weights (not committed to git)
├── data/                       ← All data (not committed to git)
├── outputs/                    ← Final deliverables
├── docker-compose.yml          ← Full VPS stack in one command
├── Makefile                    ← make download / train / serve / test
└── pyproject.toml              ← Single source of truth for dependencies
```

---

## Hardware Requirements

| Stage | Where to run | Minimum hardware |
|-------|-------------|-----------------|
| Stage 1 — Ingest | Any | 4 GB RAM, 100 GB disk, internet |
| Stage 2 — Preprocess | Laptop / VPS | 8 GB RAM, 4 cores |
| Stage 3 — Train | **GPU** | RTX 3050 / Colab T4, 8 GB VRAM |
| Stages 4–7 — VPS | VPS CPU | 4 vCPU, 8 GB RAM |
| Dashboard | VPS | 2 vCPU, 4 GB RAM |

---

## Quick Start (Local Dev)

```bash
# 1. Clone
git clone <repo>
cd road-resilience

# 2. Python environment
python -m venv .venv && source .venv/bin/activate
make install          # installs all deps from pyproject.toml

# 3. Configure
make env              # copies .env.example → .env (fill in your keys)

# 4. Run stages
make download         # Stage 1: fetch all data
make preprocess       # Stage 2: tile + mask
# (upload checkpoints from GPU training, or download pretrained)
make predict          # Stage 4: inference on Bengaluru
make postprocess      # Stage 5: binarise → skeleton → MST
make graph            # Stage 6: build + weight graph
make analyse          # Stage 7: centrality + simulation + export

# 5. Dev servers (two terminals)
make dev-api          # FastAPI on :8000
make dev-frontend     # React/Vite on :5173
```

---

## Deploy to VPS (Production)

```bash
# 1. SSH into VPS, clone repo
# 2. Fill in .env (never commit this)
cp .env.example .env
nano .env

# 3. One command to start everything
make docker-up

# Stack running at:
#   http://your-vps-ip/        → React dashboard
#   http://your-vps-ip/api/    → FastAPI REST
#   http://your-vps-ip/docs    → API documentation
#   http://your-vps-ip/streamlit/ → Streamlit fallback
#   http://your-vps-ip:5555    → Celery Flower monitoring
#   http://your-vps-ip:9090    → Prometheus metrics
#   http://your-vps-ip:3001    → Grafana dashboards
```

---

## Novel Contributions

| # | Contribution | What makes it unique |
|---|-------------|---------------------|
| 1 | **Monsoon-aware multi-temporal fusion** | Stack pre + post monsoon Sentinel-2 to fill 6-month cloud gaps |
| 2 | **SegFormer-B2 India fine-tune** | Phase 1 on DeepGlobe (global), Phase 2 on Cartosat/Resourcesat |
| 3 | **MST gap healing** | Disjoint Set Union closes skeleton breaks — guarantees connectivity |
| 4 | **Bhuvan DEM flood weighting** | Low-elevation roads → higher routing weight → flood-aware paths |
| 5 | **Fiedler value resilience index** | λ₂ of Laplacian → single number for network robustness |
| 6 | **Live WebSocket simulation** | Click a junction → instant Fiedler drop + rerouting impact |

---

## Data Sources

| Dataset | Source | Cost | Resolution |
|---------|--------|------|-----------|
| Sentinel-2 L2A | Copernicus Hub | Free | 10m |
| OSM Road Network | OpenStreetMap | Free | Vector |
| DeepGlobe Roads | Kaggle | Free | 0.5m |
| Bhuvan DEM | NRSC Bhuvan | Free | 30m |
| Cartosat-3 | (Hackathon data) | Free | 0.25m |
| Resourcesat LISS-IV | NRSC PRADAN | Free | 5.8m |

---

## Resilience Metrics

| Metric | What it means | Alert threshold |
|--------|---------------|----------------|
| **Fiedler value (λ₂)** | Algebraic connectivity — proximity to disconnection | < 0.01 |
| **Giant component ratio** | Fraction of nodes in largest connected subgraph | < 0.95 |
| **Connectivity ratio** | Fraction of reachable node pairs | < 0.90 |
| **Average path length** | Mean shortest-path distance across the network | > 2× baseline |
| **Betweenness centrality** | How often each junction appears on shortest paths | Top-50 = high risk |

---

## API Reference

Full interactive docs at `/docs` (Swagger UI).

**Key endpoints:**

```
GET  /api/v1/graph/stats           Graph statistics
GET  /api/v1/graph/geojson         Full road GeoJSON (bbox filter supported)
GET  /api/v1/graph/criticality     Criticality heatmap GeoJSON
GET  /api/v1/analysis/resilience   Fiedler value + all metrics
GET  /api/v1/analysis/gatekeeper   Top-N critical nodes ranked
POST /api/v1/analysis/simulate/node   Synchronous node removal
POST /api/v1/pipeline/run/{stage}  Trigger a pipeline stage (async)
WS   /api/v1/ws/alerts             Live simulation results
```

---

## Development

```bash
make lint             # ruff + mypy
make format           # black + isort + ruff --fix
make test             # pytest with coverage
make test-unit        # unit tests only (no data needed)
make clean            # remove __pycache__, .pytest_cache
```


---

## License

MIT License — see [LICENSE](LICENSE).  
Built for ISRO Bharatiya Antariksha Hackathon (BAH) 2026.
