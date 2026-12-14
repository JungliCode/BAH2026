const C = require("./doc_common.js");
const { titleBlock, basisNote, H1, P, Caption, imgP, tbl, buildDoc, Packer, fs } = C;
const S = "/home/jitendra-gupta/Desktop/BAH2026/";

const body = [
  ...titleBlock("DATA FLOW DIAGRAM (DFD) DOCUMENT"),

  H1("DFD Overview", 1),
  P("The DFD models the movement of data through the Route Resilience Intelligence Platform (BAH2026), a system that transforms multi-source Indian satellite imagery into a routable, resilience-aware road network for Bengaluru disaster management. The system boundary covers seven sequential pipeline stages: (1) data ingestion from Sentinel-2 L2A, Cartosat-3, Bhuvan DEM and OSM; (2) tile preprocessing and normalization; (3) SegFormer-B2 model training (two-phase: DeepGlobe pretrain → India fine-tune); (4) model inference and probability mask generation; (5) morphological skeletonisation, AI cost-map topology healing, and GeoJSON vectorisation; (6) NetworkX graph construction with endpoint snapping and bidirectional edge weighting; and (7) resilience analysis (Fiedler λ₂, betweenness centrality, Gatekeeper heatmaps) and export. A FastAPI REST + WebSocket API exposes these results to disaster-management analysts through a React + Vite + TypeScript dashboard, while a Celery + Redis asynchronous layer handles all heavy ML and graph-spectral workloads."),

  H1("DFD Level 0 — Context Diagram", 2),
  P("Fig. 1 shows the Level 0 context diagram. The platform is modelled as a single process exchanging data with four external entities: the Analyst / Disaster Manager (uploads local satellite tiles, triggers simulations, exports reports), the Administrator (manages pipeline parameters, model versions), Emergency Response / GIS Systems (consumes GeoJSON and CSV exports), and external Satellite & DEM Data Services (Copernicus Sentinel-2 Hub, NRSC Bhuvan, Kaggle DeepGlobe, OpenStreetMap via osmnx)."),
  imgP(S + "dfd0.png", 600, 297),
  Caption("Figure 1. Route Resilience Intelligence Platform — Level 0 Context Diagram"),

  H1("DFD Level 1", 3),
  P("Fig. 2 decomposes the system into seven major processes — (1.0) data ingestion, (2.0) preprocessing, (3.0) model training, (4.0) inference & segmentation, (5.0) topology healing & vectorisation, (6.0) graph construction & weighting, (7.0) resilience analysis & simulation — and four data stores: D1 Raw Data Store (satellite tiles, DEM, OSM GraphML), D2 Checkpoints Store (model weights: deepglobe_pretrain, india_finetune), D3 Graph & Metrics Store (GraphML, GeoJSON, resilience reports, centrality cache), and D4 Simulation Store (ablation results, SimulationResult objects with Fiedler delta per node removal)."),
  imgP(S + "dfd1.png", 460, 650),
  Caption("Figure 2. Route Resilience Intelligence Platform — Level 1 Data Flow Diagram"),

  H1("DFD Level 2 — Decomposition of Process 5.0: Topology Healing & Vectorisation", 4),
  P("Fig. 3 expands Process 5.0 (Topology Healing & Vectorisation), the most technically innovative step that converts a road-probability mask into a geospatially vectorised, topologically closed skeleton. It covers: (5.1) threshold application (prob > 0.50) and morphological cleaning (remove_small_objects, min_size=50); (5.2) initial morphological skeletonisation (skimage.morphology.skeletonize); (5.3) AI cost-map healing — connected-component labelling, Giant Component identification, endpoint detection (degree-1 pixels), A* pathfinding (route_through_array) over cost_map = 1/(prob+0.01) to bridge fragments, cost threshold check (cost < 15×path_length), and re-skeletonisation of the merged result; (5.4) skeleton tracing — 8-connected pixel graph construction, junction detection (degree ≠ 2), path traversal between junctions, Shapely simplification (tolerance=2.0), dead-end pruning; (5.5) pixel-to-geographic coordinate transform using tile bounding boxes and zoom-level tile math; and (5.6) GeoJSON FeatureCollection export (roads_vectorised.geojson)."),
  imgP(S + "dfd2.png", 600, 319),
  Caption("Figure 3. Level 2 — Decomposition of Process 5.0: Topology Healing & Vectorisation"),

  H1("Data Dictionary", 5),
];

const ddW = [2400, 1800, 1800, 3440];
const ddRows = [
  ["Satellite scenes + DEM", "Copernicus / NRSC / Kaggle", "Process 1.0 (Ingestion)", "Raw Sentinel-2 L2A (10 m), Cartosat-3 (0.25 m), Bhuvan DEM (30 m) raster tiles and DeepGlobe road labels (0.5 m) downloaded to data/raw/. OSM road network GraphML fetched via osmnx for ground-truth graph validation."],
  ["Preprocessed tile dataset", "Process 2.0", "D1 Raw Data Store + D2 Checkpoints", "Normalised 256×256 image tiles with ImageNet mean/std (μ=[0.485,0.456,0.406], σ=[0.229,0.224,0.225]), split into train/val sets for SegFormer-B2 training."],
  ["Model checkpoint (.pth)", "Process 3.0 (Training)", "D2 Checkpoints Store", "PyTorch state_dict saved by RoadSegFormer.save() with metadata: epoch, val_iou, optimizer_state. Two checkpoints: deepglobe_pretrain.pth (Phase 1) and segformer_sentinel_phase2.pth (Phase 2, India fine-tuned)."],
  ["Road probability mask", "Process 4.0 (Inference)", "Process 5.0", "Per-pixel road likelihood tensor output of SegFormer-B2 (logits upsampled to 256×256 via bilinear interpolation, then sigmoid-activated). Shape: (H, W), dtype float32, range [0.0, 1.0]."],
  ["Boolean skeleton", "Process 5.0 (step 5.2)", "Process 5.0 (step 5.3)", "1-pixel-wide thinned binary road mask produced by skimage.morphology.skeletonize. Input to the AI cost-map healing step."],
  ["Healed skeleton", "Process 5.0 (step 5.3)", "Process 5.0 (step 5.4)", "Skeleton with fragment gaps bridged by A* paths through cost_map = 1/(prob+0.01). Healing accepted only when path cost < 15 × path_length; output re-skeletonised to restore 1-pixel width."],
  ["Vectorised GeoJSON", "Process 5.0 (step 5.6)", "D3 Graph & Metrics Store", "FeatureCollection of LineString features (roads_vectorised.geojson) with properties: source='segformer_phase2', highway='unclassified', width=5.0. Coordinates in WGS-84 (EPSG:4326)."],
  ["NetworkX MultiDiGraph", "Process 6.0 (Graph Builder)", "D3 Graph & Metrics Store", "Weighted directed graph built by RoadGraphBuilder. Nodes: string IDs '{lat:.6f},{lon:.6f}', attributes: lat, lon, y, x. Edges: length_m, width_m, highway, osm_id, flood_risk_score, weight, geometry (WKT LineString). Endpoint snapping at 2 m tolerance prevents spurious disconnection."],
  ["ResilienceReport", "Process 7.0 (Analysis)", "D3 Graph & Metrics Store + API", "Dataclass with: fiedler_value (λ₂ via ARPACK sparse eigsh), giant_component_ratio, connectivity_ratio, n_components, avg_clustering, global_efficiency (500-node sample), n_nodes, n_edges, alert (human-readable critical warning if λ₂ < FIEDLER_WARN_THRESHOLD)."],
  ["Gatekeeper node list", "Process 7.0 (Gatekeeper)", "API / Dashboard", "Top-N ranked road junctions with composite criticality score = 0.5×betweenness_norm + 0.3×flood_risk_norm + 0.2×removal_impact_norm. Spatially deduplicated (min 200 m separation). Serialised as GeoJSON Point FeatureCollection."],
  ["Node-removal command", "Analyst (Dashboard)", "Process 7.0 (Simulator)", "POST /api/v1/analysis/simulate-node-removal with node_id ('{lat:.6f},{lon:.6f}' string). Triggers NetworkSimulator.remove_node(), which deep-copies the graph, removes the node, and recomputes full ResilienceReport."],
  ["SimulationResult", "Process 7.0 (Simulator)", "D4 Simulation Store + WebSocket", "Dataclass per ablation step: removed, removal_type, fiedler_before/after, fiedler_drop, n_components_before/after, avg_path_length_before/after, path_length_increase_pct, disconnected_nodes (up to 50), rerouting_paths (bypass coords as [[lat,lon]…])."],
  ["Exported report / GeoJSON", "Process 7.0", "Analyst / GIS Systems", "GeoJSON FeatureCollections for road edges (with flood_risk_score and highway type), critical node heatmap, and centrality scores; CSV/JSON resilience metric summaries. Served via GET /api/v1/graph/geojson and /api/v1/analysis/critical-nodes."],
  ["Pipeline task status", "Celery Worker", "Analyst (Dashboard polling)", "Celery task state (PENDING / PROGRESS / SUCCESS / FAILURE) with meta: {step, progress}. Polled via GET /api/v1/pipeline/status/{task_id}. All 7 stage tasks (run_ingest through run_analyse) report progress at key milestones."],
];
body.push(tbl(ddW, ["Data Flow / Item", "Source", "Destination", "Description"], ddRows));
body.push(basisNote("DFD basis: the processes, data stores and flows above are directly derived from the BAH2026 codebase — specifically the 7-stage pipeline in src/pipeline/, the AI cost-map topology healing in stage_05_postprocess.py, the RoadGraphBuilder in src/graph/builder.py, the ResilienceAnalyser and NetworkSimulator in src/analysis/, and the FastAPI routers and Celery tasks in src/api/ and src/workers/ — as described in the Route Resilience Intelligence Platform Review Paper submitted for ISRO BAH 2026."));

const doc = buildDoc(body, "Route Resilience Intelligence Platform — DFD Document");
Packer.toBuffer(doc).then(b => { fs.writeFileSync("/home/jitendra-gupta/Desktop/BAH2026/DFD_Document.docx", b); console.log("DFD doc written."); });