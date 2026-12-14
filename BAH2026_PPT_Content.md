# BAH2026 — PPT Slide Content
## Route Resilience Intelligence Platform
### ISRO Bharatiya Antariksha Hackathon (BAH) 2026
**Team:** JungliCode

---
---

## SLIDE 1 — Title & Group Details

**Title:**
# Route Resilience Intelligence Platform
### India's First Satellite-to-Resilience Road Network Analysis Pipeline

**Subtitle:**
> Satellite Image → SegFormer-B2 AI → Topological Healing → Resilience Graph → Interactive Dashboard

**Team:** JungliCode
**Event:** ISRO Bharatiya Antariksha Hackathon (BAH) 2026
**Live Demo:** https://bah2026.sunhacks.in/

**Tech Stack (for visual badges):**
Python · PyTorch · SegFormer-B2 · NetworkX · FastAPI · React · Docker · Redis · PostgreSQL

---
---

## SLIDE 2 — Problem Statement & Background

### Problem Statement

> *"When floods or disasters strike Bengaluru, emergency responders have NO fast, accurate, AI-powered tool to know which roads are still usable — and which critical junctions, if lost, would collapse the entire city's routing."*

### Background — 3 Key Pain Points

| # | Problem | Why it fails today |
|---|---------|-------------------|
| 1 | **Spectral Blindness** | CNN-based models (U-Net, DeepLab) break when roads are hidden under monsoon clouds or dense tree canopies. Result: broken, unroutable pixel masks. |
| 2 | **Topological Disconnect** | Semantic segmentation gives pixels — NOT graphs. A routing algorithm (Dijkstra / A*) cannot navigate a pixel map. No tool bridges this gap. |
| 3 | **Static Resilience Analysis** | Existing GIS tools give static reports. NO platform lets a disaster manager say "flood this junction" and instantly see city-wide impact. |

### Context
- Target City: **Bengaluru** (India's tech capital, highly flood-prone)
- 7 critical zones: Electronic City · Silk Board · Whitefield · MG Road · Bellandur · Yelahanka · Koramangala
- Data: Sentinel-2 L2A (10m) · Cartosat-3 (0.25m) · Bhuvan DEM (30m) · OSM

---
---

## SLIDE 3 — Objectives

### Our 4 Core Objectives

```
  [Satellite Image]
        ↓
  Obj 1: Defeat Spectral Blindness (SegFormer-B2 Vision Transformer)
        ↓
  Obj 2: Topological Healing → Routable NetworkX Graph
        ↓
  Obj 3: Quantify Resilience (Fiedler λ₂ Eigenvalue)
        ↓
  Obj 4: Real-Time Interactive Ablation Simulation
```

**Objective 1 — Defeat Spectral Blindness**
- Replace CNN (U-Net / DeepLab) with **SegFormer-B2 Vision Transformer** (~25M params)
- Self-attention = global receptive field → infers roads UNDER clouds and canopy
- Phase 1: DeepGlobe pretrain (30 epochs, lr=6e-5) | Phase 2: India fine-tune (frozen backbone, 20 epochs, lr=2e-5)

**Objective 2 — Topological Vector Healing**
- AI Cost-Map A* Healing: `cost_map = 1/(prob + 0.01)` — model guides its own repair
- `route_through_array` bridges gaps; accept if `path_cost < 15 × path_length`
- Output: fully connected **NetworkX MultiDiGraph** with 2m endpoint snapping

**Objective 3 — Fiedler Eigenvalue Resilience**
- Compute **λ₂** (second-smallest Laplacian eigenvalue) via ARPACK sparse eigsh
- λ₂ → 0 = network near disconnection | Alert threshold: λ₂ < 0.01

**Objective 4 — Interactive Ablation Simulation**
- Click junction → "flood" it → node removed → Fiedler recomputed + rerouting found
- Results streamed live via WebSocket to React dashboard

---
---

## SLIDE 4 — Literature Review Summary

*(Refer to August Submission — BAH2026_ReviewPaper.md)*

### Key Works Reviewed

| Domain | Key Papers / Methods | Finding |
|--------|---------------------|---------|
| Road Extraction | U-Net (Ronneberger, 2015), DeepLabV3 (Chen, 2018), D-LinkNet | CNN-based, limited receptive field, fail under occlusion |
| Vision Transformers | **SegFormer (Xie et al., NeurIPS 2021)** | Global self-attention solves spectral blindness |
| Skeletonization | Zhang-Suen thinning (1984), skimage morphology | 1-pixel skeleton — does NOT heal gaps |
| Graph Theory | Hagberg et al. (NetworkX, 2008) | Established library for road graph construction |
| Algebraic Connectivity | **Fiedler, M. (1973)** | λ₂ of Laplacian = definitive network rigidity metric |
| Network Science | **Newman, M.E.J. (2010)** | Betweenness centrality for bottleneck identification |
| Training Data | DeepGlobe Roads (Kaggle), Massachusetts Roads | Global labels; lacks India-specific monsoon imagery |

### Key Insight
> **The gap is NOT in segmentation — it's in the bridge between pixels and a mathematically rigorous, dynamically simulatable network graph.**

---
---

## SLIDE 5 — Research Gap Summary

*(Refer to August Submission — BAH2026_ReviewPaper.md)*

### 4 Research Gaps Identified

**Gap 1 — Spectral Blindness Gap**
- Problem: CNN kernels (3×3, 5×5) have no global context → 50m cloud cover = broken road
- Our Fix: SegFormer-B2 self-attention across full image patches

**Gap 2 — Topological Disconnect Gap**
- Problem: Literature stops at IoU/Pixel Accuracy — not at routability
- Our Fix: AI Cost-Map A* healing → Shapely trace → GeoJSON → NetworkX graph

**Gap 3 — Dynamic Simulation Gap**
- Problem: All existing resilience work = static, offline GIS reports
- Our Fix: `NetworkSimulator.remove_node()` → live Fiedler recomputation → WebSocket

**Gap 4 — Compute Architecture Gap**
- Problem: Research models run as Python scripts — block web servers
- Our Fix: FastAPI + Celery + Redis — ML decoupled from API

### Comparative Table

| Feature | Existing Systems | BAH2026 Innovation |
|---------|-----------------|-------------------|
| Model | U-Net / DeepLab (CNN) | **SegFormer-B2 (Vision Transformer)** |
| Occlusion Handling | Poor | **Excellent — global self-attention** |
| Output | Binary pixel masks | **Topologically healed NetworkX graph** |
| Healing Algorithm | None | **AI Cost-Map A* + MST/Union-Find** |
| Resilience Metric | Static degree centrality | **Dynamic Fiedler Eigenvalue (λ₂)** |
| User Interface | Offline GIS software | **Real-Time Interactive React Dashboard** |
| Architecture | Synchronous Python scripts | **Async FastAPI + Celery + Redis** |

---
---

## SLIDE 6 — Requirement Analysis

### Functional Requirements

| FR# | Requirement | Implementation |
|-----|------------|---------------|
| FR1 | Upload satellite tile → AI road mask | POST /api/v1/pipeline/run/ → SegmentationService |
| FR2 | View Bengaluru road graph on map | GET /api/v1/graph/geojson → Leaflet MapCanvas |
| FR3 | Compute Fiedler λ₂ resilience score | GET /api/v1/analysis/resilience → ResilienceAnalyser |
| FR4 | View Gatekeeper heatmap (top 50 nodes) | GET /api/v1/analysis/critical-nodes → GatekeeperAnalyser |
| FR5 | Click junction to simulate flood | POST /api/v1/analysis/simulate-node-removal |
| FR6 | View rerouting bypass path | NetworkSimulator.remove_node() → Dijkstra |
| FR7 | Run pipeline stages | POST /api/v1/pipeline/run/{stage} → Celery task |
| FR8 | Monitor task progress | GET /api/v1/pipeline/status/{task_id} |
| FR9 | Live simulation updates | WebSocket /api/v1/alerts/ws |
| FR10 | Export road network as GeoJSON | GET /api/v1/graph/geojson |

### Non-Functional Requirements

| NFR# | Requirement | Target | How Met |
|------|------------|--------|---------|
| NFR1 | API response time | < 500ms cached | GraphService in-memory + TTL cache |
| NFR2 | ML non-blocking | 0ms API blocking | Celery + Redis async offload |
| NFR3 | Multi-user concurrent | Multiple analysts | Gunicorn 4 workers + Celery |
| NFR4 | Availability | 99% uptime | Docker restart:unless-stopped + health checks |
| NFR5 | Security | CORS restricted | FastAPI CORS + Nginx SSL |
| NFR6 | Observability | Full tracing | Prometheus + structlog + Sentry |
| NFR7 | Data integrity | Graph persists | GraphML on Docker volume /data |
| NFR8 | Portability | VPS/cloud/local | Full Docker Compose (7 services) |
| NFR9 | Test coverage | ≥ 70% | pytest-cov gate in pyproject.toml |
| NFR10 | HTTPS | Encrypted traffic | Let's Encrypt Certbot + Nginx |

---
---

## SLIDE 7 — Proposed Methodology

### Full Pipeline

```
Satellite Image (Sentinel-2 / Cartosat-3 / local upload)
         │
   SegFormer-B2 Inference (25M params)
   Phase 1: DeepGlobe pretrain | Phase 2: India fine-tune
         │ prob mask [0,1]
   Threshold (>0.50) + remove_small_objects
         │ boolean mask
   skimage.morphology.skeletonize()
         │ raw skeleton
   AI Cost-Map A* Healing
   cost_map = 1/(prob+0.01)
   route_through_array: accept if cost < 15×length
         │ healed skeleton
   trace_skeleton() → 8-connected traversal → Shapely simplify
         │ roads_vectorised.geojson
   RoadGraphBuilder (2m endpoint snapping)
         │ NetworkX MultiDiGraph
   ResilienceAnalyser: Fiedler λ₂ (ARPACK eigsh)
   GatekeeperAnalyser: 0.5×betweenness + 0.3×flood_risk
   NetworkSimulator: remove_node() → Dijkstra bypass
         │
   React Dashboard (bah2026.sunhacks.in)
```

### Algorithms & Their Complexity

| Algorithm | Purpose | Complexity |
|-----------|---------|------------|
| SegFormer-B2 Self-Attention | Road extraction under occlusion | Hierarchical — efficient |
| Zhang-Suen Skeletonisation | 1-pixel-wide road thinning | O(W×H) |
| A* Cost-Map Healing | Bridge skeleton fragments | O(W×H log WH) |
| ARPACK Sparse Eigsh | Fiedler λ₂ computation | O(k × nnz) sparse |
| Dijkstra | Rerouting bypass path | O((V+E) log V) |
| Betweenness Centrality | Gatekeeper ranking | O(VE) — sampled |
| Endpoint Snapping | Prevent spurious disconnection | O(N) → KD-tree upgrade planned |

### Technology Stack

```
AI / ML        SegFormer-B2 · PyTorch 2.1 · HuggingFace Transformers 4.37+
Topology       skimage.morphology · scipy.ndimage · Shapely 2.0
Graph          NetworkX 3.2 · SciPy ARPACK (sparse eigsh)
Backend        FastAPI 0.109 · Uvicorn · Gunicorn
Async          Celery 5.3 · Redis 7 (broker + result backend)
Database       PostgreSQL 16 + PostGIS · SQLAlchemy async · aiosqlite
Frontend       React 18 · Vite · TypeScript · Leaflet.js
State/Data     Zustand · Axios + React Query · WebSocket
DevOps         Docker Compose (7 services) · Nginx · Let's Encrypt
Monitoring     Prometheus · structlog · Sentry SDK
```

---
---

## SLIDE 8 — System Design

### DFD Summary

**Level 0 — Context (4 external entities):**
- Analyst/Disaster Manager ↔ System (tiles in, GeoJSON + Fiedler + heatmap out)
- Administrator → System (model config, pipeline params)
- Satellite & DEM Services → System (Sentinel-2, Cartosat, Bhuvan, OSM)
- Emergency Response/GIS ← System (GeoJSON exports, CSV reports)

**Level 1 — 7 Major Processes:**
```
1.0 Ingest → 2.0 Preprocess → 3.0 Train → 4.0 Infer → 5.0 Heal → 6.0 Graph → 7.0 Analyse
```

**Level 2 — Process 5.0 (Topology Healing) Decomposed:**
```
5.1 Threshold & Clean → 5.2 Skeletonise → 5.3 AI A* Heal → 5.4 Trace → 5.5 Geo Transform → 5.6 GeoJSON Export
```

---

### ER Diagram — 11 Entities

```
USER ──1:N──► REGION ──1:N──► IMAGE_SCENE ──1:N──► PROCESSING_JOB
                                                          ├──1:0..1──► MODEL_CHECKPOINT
                                                          └──1:0..1──► ROAD_GRAPH
                                                                           ├──1:N──► NODE
                                                                           ├──1:N──► EDGE (src→NODE, dst→NODE)
                                                                           ├──1:N──► RESILIENCE_REPORT
                                                                           └──1:N──► SIMULATION ──1:N──► SIM_STEP
                                                                                                          (FK→NODE)
```

---

### System Architecture — 7 Layers

| Layer | Components |
|-------|-----------|
| External Data | Sentinel-2 · Cartosat-3 · Bhuvan DEM · DeepGlobe · OSM |
| Client | React 18 + Vite + TypeScript · LocalImageDashboard · GridDashboard |
| API | FastAPI · 4 routers · GraphService singleton · Prometheus |
| Async | Redis 7 broker → Celery (3 queues: pipeline / analysis / default) |
| AI & Compute | SegFormer-B2 · A* Healing · ARPACK Fiedler · GatekeeperAnalyser |
| Data | PostgreSQL+PostGIS · GraphML volume · HuggingFace cache |
| Infrastructure | Nginx SSL · rr-api · rr-worker · rr-frontend · rr-redis · rr-postgres · rr-certbot |

---
---

## SLIDE 9 — SRS Summary

### System Scope
End-to-end, production-deployed web platform transforming Indian satellite imagery into an interactive road resilience dashboard for Bengaluru.
**Live:** https://bah2026.sunhacks.in/

### User Classes

| User | Primary Actions |
|------|----------------|
| Analyst / Disaster Manager | Upload tiles, view graph, run simulations, export GeoJSON |
| Administrator | Trigger pipeline, set model versions, view Prometheus logs |
| Emergency Response System | Consume REST API — GeoJSON, CSV, resilience metrics |

### System Constraints (from constants.py)
- Bengaluru BBox: 77.38°E–77.84°E, 12.73°N–13.18°N (EPSG:32643 UTM 43N)
- Sentinel-2 max cloud cover: **80%** (intentional — trains occlusion robustness)
- Tile size: 512×512 px with 64 px overlap (stride = 448 px)
- Fiedler alert threshold: λ₂ < **0.01**
- Node snapping tolerance: **2 metres**
- Max GeoJSON features per response: **5,000**
- Dice Loss weight: 0.6 / BCE Loss weight: 0.4
- Phase 1: 30 epochs, lr=6e-5 | Phase 2: 20 epochs, lr=2e-5

### External Interfaces
- Copernicus Hub (Sentinel-2 L2A download)
- NRSC Bhuvan (DEM 30m data)
- OpenStreetMap via osmnx (ground-truth graph validation)
- HuggingFace Hub (nvidia/segformer-b2-finetuned-ade-512-512)

---
---

## SLIDE 10 — Industry Relevance & Mentor Feedback

### Who Needs This?

| Organization | Use Case |
|-------------|---------|
| ISRO / NRSC | National disaster resilience mapping using free Indian satellite data |
| NDMA | Pre-disaster vulnerability assessment, evacuation route planning |
| BBMP / City Corporation | Road infrastructure investment prioritization |
| Indian Army / NDRF | First responder routing during active disasters |
| Smart Cities Mission | AI-powered urban resilience scoring for 100 Smart Cities |

### Why This Platform Is Unique
- **Free open data only** — Sentinel-2, Bhuvan DEM, OSM → deployable for ANY Indian city
- **Real-time** vs existing 72–96 hour GIS survey turnaround
- **Quantified resilience** — single λ₂ number = entire city's structural rigidity
- **Interactive simulation** — disaster planners can test "what if" scenarios before disasters happen
- **Production deployed** — not a demo, running at bah2026.sunhacks.in

### Societal Impact
1. **Pre-Disaster:** Identify weak junctions → reinforce before monsoon hits
2. **During Crisis:** Live satellite feeds update graph → reroute responders in real-time
3. **Post-Disaster:** Generate official GeoJSON damage reports for NDMA

### Mentor Feedback
> *(Fill in during presentation)*
- Feedback Point 1: _______________
- Feedback Point 2: _______________
- Action Taken: _______________

---
---

## SLIDE 11 — Current Progress / Work Completed

### ✅ Fully Implemented

| Module | File | Lines | Status |
|--------|------|--------|--------|
| SegFormer-B2 model | `src/models/segformer.py` | 177 | ✅ Done |
| AI Cost-Map Topology Healing | `stage_05_postprocess.py` | 311 | ✅ Done |
| Fiedler λ₂ Resilience Engine | `src/analysis/resilience.py` | 185 | ✅ Done |
| Ablation Simulator | `src/analysis/simulator.py` | 242 | ✅ Done |
| Gatekeeper Heatmap | `src/analysis/gatekeeper.py` | 147 | ✅ Done |
| Road Graph Builder | `src/graph/builder.py` | 203 | ✅ Done |
| GraphService (in-memory API) | `src/services/graph_service.py` | 283 | ✅ Done |
| FastAPI REST + WebSocket | `src/api/` (4 routers) | 25+ endpoints | ✅ Done |
| Celery + Redis (7 tasks) | `src/workers/tasks.py` | 131 | ✅ Done |
| React Dashboard (2 pages) | `LocalImageDashboard.tsx` + `GridDashboard.tsx` | 810 | ✅ Done |
| 20+ React components | `components/shared/` · `components/tabs/` | — | ✅ Done |
| Docker Compose (7 services) | `docker-compose.yml` | — | ✅ Done |
| Live Deployment | https://bah2026.sunhacks.in/ | — | ✅ Live |
| Phase3 resilience pipeline | `src/phase3/` (10 files) | 880 | ✅ Done |
| System Architecture Doc | `System_Architecture_Document.docx` | — | ✅ Done |
| DFD Document (3 levels) | `DFD_Document.docx` | — | ✅ Done |
| ER Diagram Document | `ER_Diagram_Document.docx` | — | ✅ Done |

### 🔄 Next Steps

| Item | Notes |
|------|-------|
| `flood_risk_score` from Bhuvan DEM | Field exists in graph, DEM wiring pending |
| Full DB schema migration | PostgreSQL configured, migrations to run |
| Stage 04 predict (standalone) | Currently embedded in Stage 05 |
| KD-tree for node snapping | Performance upgrade for large city graphs |

### Project Stats
```
Total Python files:      85+
Total TypeScript files:  35+
Total lines of code:   12,139+
Test files:              15+
API endpoints:           25+
Docker services:          7
```

---

*BAH2026 · Team JungliCode · ISRO Bharatiya Antariksha Hackathon 2026*
*Generated by Antigravity IDE*
