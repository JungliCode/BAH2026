# Route Resilience Intelligence Platform — ISRO BAH 2026
### India's First Satellite-to-Resilience Road Network Analysis Pipeline

> **Live Prototype: [https://bah2026.sunhacks.in/](https://bah2026.sunhacks.in/)**

> **Multi-temporal Sentinel-2 + SegFormer-B2 + NetworkX + Bhuvan DEM →  
> Interactive road resilience dashboard for Bengaluru disaster management**

[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61dafb)](https://react.dev)
[![Celery](https://img.shields.io/badge/Celery-Distributed-orange)](https://celeryproject.org)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

---

## What This Does

This system extracts road networks from satellite imagery, builds a topological graph, and quantifies how resilient Bengaluru's road infrastructure is to flooding, disaster, or targeted disruption — all using free, open-source Indian satellite data.

We completely bypass legacy pixel-segmentation. Using a fine-tuned SegFormer-B2 Vision Transformer, our AI leverages self-attention to "hallucinate" and connect road paths entirely occluded by clouds or tree canopies. We then translate this semantic mask into a topologically healed, routable vector graph via Disjoint Sets and MST algorithms.

**Pipeline: Satellite Image → SegFormer Mask → Topological Skeleton → NetworkX Graph → Fiedler Resilience Score → React Dashboard**

---

## System Architecture

```text
road-resilience/
├── src/                        ← Python backend & AI Engine
│   ├── api/                    ← FastAPI REST Server & Routers
│   ├── models/                 ← SegFormer-B2, PyTorch model definitions
│   ├── phase3/                 ← Visualisation & Resilience pipelines
│   ├── pipeline/               ← Local Inference orchestrators
│   ├── graph/                  ← NetworkX graph construction & MST Healing
│   ├── services/               ← GraphService & AnalysisService 
│   ├── workers/                ← Celery tasks (Heavy Inference offloading)
│   └── utils/                  ← Image processing, geo utilities
├── frontend/                   ← React + Vite + TypeScript Frontend
│   ├── src/components/         ← Glassmorphic UI components, Maps
│   ├── src/pages/              ← Local Image Dashboard, Global Dashboard
│   ├── src/api/                ← Axios queries & React Query hooks
│   └── src/store/              ← Zustand state management
├── deploy/                     ← Production DevOps 
│   ├── Dockerfile.api          ← FastAPI & Celery Container
│   ├── Dockerfile.frontend     ← React build & static serving
│   └── nginx/                  ← Host-based Nginx Reverse Proxy Configs
├── docker-compose.prod.yml     ← Full Production Stack deployment
└── pyproject.toml              ← Single source of truth for dependencies
```

---

## Technical Innovation

| # | Contribution | What makes it unique |
|---|-------------|---------------------|
| 1 | **Defeating Spectral Blindness** | Replaced traditional CNNs with SegFormer-B2 Vision Transformers. Broad receptive fields infer continuous road geometry across visual obstructions like clouds and dense trees. |
| 2 | **Topological Vector Healing** | Morphological skeletonization paired with Euclidean trajectory healing (MST + Disjoint Sets) bridges fragmented segments into a fully closed NetworkX graph. |
| 3 | **Asynchronous AI Architecture** | Heavy ML workloads are offloaded via a robust Celery + Redis message broker system, keeping the FastAPI backend fully responsive for concurrent users. |
| 4 | **Fiedler Eigenvalue Tracking** | We compute the Algebraic Connectivity (λ₂ of the Laplacian matrix) to represent the entire network's structural rigidity as a single, dynamic metric. |
| 5 | **Gatekeeper Node Heatmaps** | Identifies top critical bottlenecks using Betweenness Centrality, alerting planners to single points of failure. |
| 6 | **Interactive Ablation Simulation** | Users can upload local satellite imagery, click on a generated junction (simulating a flood), and instantly see the global resilience drop and new shortest-path routing. |

---

## Production Deployment (VPS)

The system is fully containerized and runs behind a host-level Nginx reverse proxy with SSL termination.

```bash
# 1. SSH into VPS, clone repo
git clone https://github.com/JungliCode/BAH2026.git
cd BAH2026

# 2. Start the Production Stack
docker compose -f docker-compose.prod.yml up -d --build

# 3. View Live Architecture
# - https://bah2026.sunhacks.in/            (React Frontend)
# - https://bah2026.sunhacks.in/api/v1/...  (FastAPI Backend)
```

---

## Development (Local)

### 1. Backend (FastAPI + Celery)
```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
make dev-api
```

### 2. Frontend (React)
```bash
cd frontend
npm install
npm run dev
```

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

## License

MIT License — see [LICENSE](LICENSE).  
Built by **JungliCode** for **ISRO Bharatiya Antariksha Hackathon (BAH) 2026**.
