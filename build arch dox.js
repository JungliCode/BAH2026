const C = require("./doc_common.js");
const { titleBlock, basisNote, H1, P, Caption, imgP, tbl, buildDoc, Packer, fs } = C;
const S2 = "/home/jitendra-gupta/Desktop/BAH2026/";

const body = [
  ...titleBlock("SYSTEM ARCHITECTURE DOCUMENT"),

  H1("Architecture Overview", 1),
  P("The Route Resilience Intelligence Platform (BAH2026) is organised as a seven-layer, asynchronous N-tier system built for ISRO's Bharatiya Antariksha Hackathon 2026. The platform transforms multi-source Indian satellite imagery (Sentinel-2 L2A, Cartosat-3, Bhuvan DEM) into a topologically healed, resilience-quantified, interactively simulatable road network graph for Bengaluru disaster management. Vision-Transformer inference (SegFormer-B2, ~25M params) and graph-spectral computation (Fiedler eigenvalue λ₂ via ARPACK sparse eigensolver) are decoupled from the interactive dashboard through a Celery + Redis asynchronous worker architecture. A React + Vite + TypeScript frontend communicates with a FastAPI REST API and a WebSocket channel that pushes live resilience updates during ablation simulations."),

  H1("System Architecture Diagram", 2),
  imgP(S2 + "architecture.png", 500, 653),
  Caption("Figure 5. Route Resilience Intelligence Platform — System Architecture Diagram"),

  H1("Layer Descriptions", 3),
];

const lW = [2300, 7640];
const lRows = [
  ["External Data Sources", "Sentinel-2 L2A (10 m, Copernicus Hub), Cartosat-3 (0.25 m, hackathon data), Bhuvan DEM (30 m, NRSC), DeepGlobe Roads (0.5 m, Kaggle — training labels), and OpenStreetMap road network (ground-truth graph validation via osmnx). Seven Bengaluru locations are targeted: Electronic City, Silk Board, Whitefield, MG Road, Bellandur Lake, Yelahanka, and Koramangala."],
  ["Client / Presentation Layer", "A React 18 + Vite + TypeScript web dashboard (glassmorphic UI) with two primary pages: LocalImageDashboard.tsx — analyst uploads a local satellite tile, triggers on-demand SegFormer-B2 inference, and sees the AI road mask overlaid on the image; GridDashboard.tsx — Bengaluru-wide road graph rendered on a Leaflet map with Gatekeeper heatmaps, Fiedler resilience charts, and interactive ablation simulation. State is managed with Zustand; server data is fetched via Axios + React Query hooks; live simulation progress arrives over a WebSocket connection."],
  ["API & Service Layer (FastAPI)", "FastAPI (v0.109+) serves four routers under /api/v1: graph_router (GeoJSON, stats, node detail, nearest-node, shortest-path), analysis_router (resilience report, centrality scores, critical nodes, simulate-node-removal, simulate-edge-closure), pipeline_router (trigger / status for any of the 7 Celery pipeline stages), and alerts_router (WebSocket push + alert history). A GraphService singleton is preloaded at startup into app.state from the saved GraphML, so all map and metric requests are served from in-memory NetworkX with a configurable TTL cache. Prometheus counters + histograms instrument every request; GZip middleware compresses responses over 1 KB; structlog provides structured JSON logging."],
  ["Asynchronous Processing Layer (Celery + Redis)", "A Redis 7 broker (AOF-persistent, 512 MB cap) queues work across three Celery queues: pipeline, analysis, and default. Seven Celery tasks cover every pipeline stage: run_ingest → run_preprocess → run_train → run_predict → run_postprocess → run_graph → run_analyse. A BaseTask mixin adds structured logging for every lifecycle event. A nightly run_osm_delta_check task compares the live OSM road network against the stored manifest and triggers re-ingestion when a significant delta is detected. Worker concurrency is set to 2 on the VPS, configurable via docker-compose environment variables."],
  ["AI & Computation Layer", "Stage 3 (stage_03_train.py) trains RoadSegFormer in two phases: Phase 1 pre-trains on DeepGlobe (global, high-quality road labels); Phase 2 fine-tunes on Indian satellite data with the SegFormer-B2 backbone frozen (only the decode head is trained). Stage 5 (stage_05_postprocess.py) applies the model to Bengaluru tiles, then runs the two-phase topology healing pipeline: (a) ai_cost_map_healing() uses A* pathfinding (skimage route_through_array) over a cost map derived from the model's own probability output to bridge skeleton fragments; (b) trace_skeleton() converts the healed skeleton into geospatial LineStrings with 8-connectivity traversal and Shapely simplification."],
  ["Data Layer", "PostgreSQL 16 + PostGIS (postgis/postgis:16-3.4-alpine) stores persistent relational data (users, regions, jobs, graphs, simulations). NetworkX graphs are serialised to GraphML and loaded into the in-memory GraphService at startup. Raw satellite tiles, segmentation masks, and model checkpoints are stored on a shared Docker volume (/data). HuggingFace model weights are cached in /data/hf_cache (TRANSFORMERS_CACHE + HF_HOME). A lightweight SQLite + aiosqlite option is available for local development via SQLAlchemy async."],
  ["Infrastructure & DevOps", "Seven Docker Compose services: rr-api (FastAPI + Gunicorn, 4 UvicornWorkers), rr-worker (Celery, same Docker image, different entrypoint), rr-frontend (React static build served by Nginx in the container), rr-redis, rr-postgres, rr-certbot (Let's Encrypt auto-renewal), and rr-nginx (host-level reverse proxy with SSL termination on bah2026.sunhacks.in). All services communicate over the rr-net bridge network. Health checks are defined for api, redis, postgres, and nginx. Production deployment is one command: docker compose -f docker-compose.prod.yml up -d --build."],
];
body.push(tbl(lW, ["Layer", "Description"], lRows));

body.push(H1("Technology Stack", 4));
const tW = [2300, 7640];
const tRows = [
  ["AI Perception", "SegFormer-B2 Vision Transformer (nvidia/mit-b2 backbone, ~25M params), HuggingFace Transformers 4.37+, PyTorch 2.1+, torchvision, albumentations, segmentation-models-pytorch"],
  ["Topology Healing", "skimage morphological skeletonisation, scipy.ndimage label + convolve, skimage.graph.route_through_array (A* cost-map healing), Shapely 2.0 LineString simplification, NetworkX pixel graph traversal"],
  ["Graph Processing", "NetworkX 3.2 MultiDiGraph, endpoint snapping with 2 m Euclidean tolerance, geodesic edge weighting (pyproj), GeoJSON serialisation, GraphML persistence, osmnx for OSM ground-truth loading"],
  ["Resilience Analytics", "SciPy sparse ARPACK eigensolver (eigsh, k=2, SM) for Fiedler λ₂, NetworkX betweenness/closeness centrality, global efficiency (500-node sample approximation), composite Gatekeeper score (0.5×betweenness + 0.3×flood_risk + 0.2×removal_impact)"],
  ["Backend Services", "FastAPI 0.109, Uvicorn + Gunicorn (production), Celery 5.3 + Redis 7, WebSockets 12, python-multipart, aiofiles, structlog, prometheus-client, sentry-sdk, orjson"],
  ["Data Storage", "PostgreSQL 16 + PostGIS 3.4, SQLAlchemy 2.0 async + aiosqlite, Redis AOF persistence, Docker named volumes (rr-data, rr-redis, rr-postgres, rr-logs)"],
  ["Frontend", "React 18, Vite, TypeScript, Leaflet.js, Zustand (state), Axios + React Query (data fetching), WebSocket client, glassmorphic CSS"],
  ["Infrastructure", "Docker Compose (7 services), Nginx 1.25 (reverse proxy + SSL), Let's Encrypt Certbot (auto-renew), VPS production host (bah2026.sunhacks.in), GPU inference (CUDA-capable device, falls back to CPU)"],
  ["Developer Tooling", "pyproject.toml (hatchling), Ruff linter, Black formatter, mypy (strict), pytest + pytest-asyncio + pytest-cov (≥70% coverage gate), pre-commit hooks, JupyterLab for notebook-based exploration"],
];
body.push(tbl(tW, ["Concern", "Technology"], tRows));
body.push(basisNote("Architecture basis: the layers and components above implement the four core innovations of the Route Resilience Intelligence Platform — (1) SegFormer-B2 Vision Transformer to defeat spectral blindness, (2) AI cost-map A* healing + MST/Union-Find topological vector healing, (3) real-time Fiedler eigenvalue (λ₂) resilience tracking with interactive ablation simulation, and (4) asynchronous FastAPI/Celery/Redis N-tier architecture — as described in the BAH2026 Review Paper and directly reflected in the src/ codebase structure."));

const doc = buildDoc(body, "Route Resilience Intelligence Platform — System Architecture Document");
Packer.toBuffer(doc).then(b => { fs.writeFileSync("/home/jitendra-gupta/Desktop/BAH2026/System_Architecture_Document.docx", b); console.log("Architecture doc written."); });