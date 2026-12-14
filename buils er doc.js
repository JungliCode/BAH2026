const C = require("./doc_common.js");
const { titleBlock, basisNote, H1, P, Caption, imgP, tbl, buildDoc, Packer, fs } = C;
const S1 = "/home/jitendra-gupta/Desktop/BAH2026/";

const body = [
  ...titleBlock("ENTITY-RELATIONSHIP (ER) DIAGRAM DOCUMENT"),

  H1("ER Overview", 1),
  P("The entity-relationship model below covers all persistent data of the Route Resilience Intelligence Platform (BAH2026). It spans: platform users and their geographic area-of-interest regions; satellite image scenes and the Celery-backed pipeline processing jobs run against them; the SegFormer-B2 model checkpoints produced by training; the healed NetworkX road graphs with their constituent nodes and edges (including synthetic MST/Union-Find bridge edges inserted during topology healing); the pre-computed resilience metrics and centrality scores cached per graph; and the interactive ablation simulations run by disaster-management analysts. The model uses crow's-foot notation: PK marks a primary key, FK a foreign key, and each relationship line is annotated with its verb phrase and cardinality."),

  H1("Entity-Relationship Diagram", 2),
  imgP(S1 + "er.png", 470, 531),
  Caption("Figure 4. Route Resilience Intelligence Platform — Entity-Relationship Diagram"),

  H1("Entity Dictionary", 3),
];

const eW = [1700, 4200, 3540];
const eRows = [
  ["USER", "user_id (PK), name, email, password_hash, role {analyst|admin}, created_at", "A platform account. Role distinguishes Analyst / Disaster Manager (who uploads tiles, runs simulations, and exports reports) from Administrator (who manages model versions and pipeline parameters). Maps to FastAPI auth middleware and the CORS-protected API."],
  ["REGION", "region_id (PK), created_by (FK→USER), name, city, bbox (minlon,minlat,maxlon,maxlat), created_at", "An analyst-defined area of interest (AOI) that scopes imagery requests and pipeline jobs. For BAH2026 the primary city is Bengaluru with seven target zones: Electronic City, Silk Board, Whitefield, MG Road, Bellandur Lake, Yelahanka, Koramangala."],
  ["IMAGE_SCENE", "scene_id (PK), region_id (FK→REGION), source {sentinel2|cartosat3|bhuvan_dem|deepglobe}, acquired_at, cloud_cover_pct, resolution_m, crs, zoom_level, tile_x, tile_y, file_uri", "One acquired satellite or DEM scene covering a region. Source drives the preprocessing normalisation (ImageNet mean/std for optical; DEM-specific pipeline for elevation). Zoom level and tile coordinates (tile_x, tile_y) enable pixel-to-geographic bounding-box conversion used in trace_skeleton()."],
  ["PROCESSING_JOB", "job_id (PK), scene_id (FK→IMAGE_SCENE), requested_by (FK→USER), celery_task_id, stage {ingest|preprocess|train|predict|postprocess|graph|analyse}, status {queued|running|success|failed}, model_version, params (JSON), started_at, finished_at, elapsed_s, error_msg", "One Celery task execution for a specific pipeline stage against a scene. celery_task_id maps to the Celery result backend (Redis DB 2) for status polling via GET /api/v1/pipeline/status/{task_id}. params stores stage-specific configuration (e.g., probability threshold, snap_tolerance_m, top_n_gatekeepers)."],
  ["MODEL_CHECKPOINT", "checkpoint_id (PK), job_id (FK→PROCESSING_JOB), phase {deepglobe_pretrain|india_finetune}, epoch, val_iou, file_path, created_at, is_latest", "A SegFormer-B2 checkpoint saved by RoadSegFormer.save(). Stores model_state_dict, epoch, val_iou, and optional optimizer_state_dict. RoadSegFormer.from_latest() resolves the active checkpoint using priority: india_finetune → deepglobe_pretrain → fresh initialisation."],
  ["ROAD_GRAPH", "graph_id (PK), job_id (FK→PROCESSING_JOB), version, n_nodes, n_edges, n_components, is_healed, snap_tolerance_m, graphml_uri, geojson_uri, created_at", "The NetworkX MultiDiGraph produced by RoadGraphBuilder after topology healing. is_healed=true when the AI cost-map A* healing pass has been applied. graphml_uri points to the serialised GraphML file loaded by GraphService at API startup. geojson_uri points to roads_vectorised.geojson served by GET /api/v1/graph/geojson."],
  ["NODE", "node_id (PK, format '{lat:.6f},{lon:.6f}'), graph_id (FK→ROAD_GRAPH), lat, lon, degree_in, degree_out, betweenness, closeness, flood_risk_score, is_gatekeeper, gatekeeper_rank", "A road junction or endpoint in a NetworkX graph. node_id is the deterministic string key used throughout the codebase. betweenness and closeness are computed by CentralityAnalyser and cached with TTL in GraphService. flood_risk_score is set by graph/weighter.py using Bhuvan DEM elevation data. is_gatekeeper and gatekeeper_rank are set by GatekeeperAnalyser (composite score: 0.5×betweenness_norm + 0.3×flood_risk_norm + 0.2×removal_impact_norm)."],
  ["EDGE", "edge_id (PK), graph_id (FK→ROAD_GRAPH), src_node_id (FK→NODE), dst_node_id (FK→NODE), length_m, width_m, highway_type, osm_id, weight, flood_risk_score, is_synthetic, geometry_wkt, confidence", "A road segment between two nodes. is_synthetic=true for edges inserted by the AI cost-map healing step (bridges across skeleton gaps). confidence stores the A* path cost ratio for synthetic edges. geometry_wkt stores the WKT LineString used for rerouting coordinate extraction in NetworkSimulator.remove_node(). weight defaults to length_m but is adjusted by graph/weighter.py for flood risk."],
  ["RESILIENCE_REPORT", "report_id (PK), graph_id (FK→ROAD_GRAPH), fiedler_value, giant_component_ratio, connectivity_ratio, n_components, avg_clustering, global_efficiency, n_nodes, n_edges, alert_text, computed_at, cache_expires_at", "Snapshot of all resilience metrics computed by ResilienceAnalyser for a graph state. fiedler_value (λ₂) is the second-smallest Laplacian eigenvalue, computed via SciPy ARPACK sparse eigsh (k=2, which='SM'). global_efficiency is approximated over a 500-node sample. alert_text is set when λ₂ < FIEDLER_WARN_THRESHOLD. cache_expires_at implements the GraphService TTL cache (settings.cache_ttl_seconds)."],
  ["SIMULATION", "sim_id (PK), graph_id (FK→ROAD_GRAPH), created_by (FK→USER), name, mode {node_removal|edge_closure|batch_top_n}, n_steps, created_at", "One ablation run — a named sequence of simulated node or edge removals against a specific road graph, initiated by a disaster-management analyst via POST /api/v1/analysis/simulate-node-removal or /simulate-edge-closure. Batch mode (mode=batch_top_n) streams results via WebSocket using NetworkSimulator.simulate_top_n() generator."],
  ["SIM_STEP", "step_id (PK), sim_id (FK→SIMULATION), step_no, removed_node_id (FK→NODE, nullable), removed_edge_u, removed_edge_v, removal_type {node|edge}, fiedler_before, fiedler_after, fiedler_drop, n_components_before, n_components_after, avg_path_length_before, avg_path_length_after, path_length_increase_pct, disconnected_nodes (JSON array, max 50), rerouting_paths (JSON), computed_at", "One removal step within a simulation. fiedler_drop = fiedler_before − fiedler_after quantifies the resilience cost of losing this junction. disconnected_nodes lists nodes whose weakly-connected-component membership changed. rerouting_paths['bypass'] contains [[lat,lon],...] coordinates of the shortest bypass route through the damaged graph, computed by Dijkstra on the two highest-degree neighbors of the removed node."],
];
body.push(tbl(eW, ["Entity", "Key Attributes", "Description"], eRows));

body.push(H1("Key Relationships", 4));
const rW = [2500, 1400, 5740];
const rRows = [
  ["USER — REGION", "1 : N", "A user creates zero or more geographic AOI regions. Each region is owned by exactly one user (created_by FK)."],
  ["REGION — IMAGE_SCENE", "1 : N", "A region is covered by one or more acquired scenes over time (Sentinel-2, Cartosat-3, Bhuvan DEM). Each scene belongs to exactly one region."],
  ["IMAGE_SCENE — PROCESSING_JOB", "1 : N", "A scene can be processed multiple times (e.g., once per pipeline stage, or re-run after model update). Each job processes exactly one scene."],
  ["USER — PROCESSING_JOB", "1 : N", "A user requests pipeline jobs. Each job is requested by exactly one user."],
  ["PROCESSING_JOB — MODEL_CHECKPOINT", "1 : 0..1", "A training job (stage=train) produces at most one model checkpoint per phase. RoadSegFormer.from_latest() resolves which checkpoint is active."],
  ["PROCESSING_JOB — ROAD_GRAPH", "1 : 0..1", "A successful postprocess or graph job produces exactly one road graph. Re-running creates a new graph row with an incremented version."],
  ["ROAD_GRAPH — NODE", "1 : N", "A graph contains many road junction nodes. Each node belongs to exactly one graph. Node IDs are deterministic ('{lat:.6f},{lon:.6f}') via RoadGraphBuilder._get_or_create_node()."],
  ["ROAD_GRAPH — EDGE", "1 : N", "A graph contains many road segment edges (bidirectional by default: u→v and v→u). Synthetic edges (is_synthetic=true) are inserted by the AI cost-map healing step."],
  ["NODE — EDGE (src/dst)", "N : M", "Each edge connects exactly one source node to one destination node. A node can be the source or destination of many edges (its degree is stored on the NODE entity)."],
  ["ROAD_GRAPH — RESILIENCE_REPORT", "1 : N", "A graph can have multiple resilience reports over time (e.g., pre- and post-ablation). Each report captures a complete metric snapshot at a point in time."],
  ["ROAD_GRAPH — SIMULATION", "1 : N", "A graph can be the subject of many ablation simulations. Each simulation targets exactly one graph version."],
  ["USER — SIMULATION", "1 : N", "A user initiates zero or more simulations. Each simulation is started by exactly one user."],
  ["SIMULATION — SIM_STEP", "1 : N", "A simulation is an ordered sequence of node or edge removal steps. Each step belongs to exactly one simulation and records full before/after resilience delta."],
  ["NODE — SIM_STEP (removed_node)", "1 : 0..N", "A node may appear as the removed node in zero or more simulation steps across different simulations."],
];
body.push(tbl(rW, ["Relationship", "Cardinality", "Meaning"], rRows));
body.push(basisNote("ER basis: entities and relationships are derived directly from the BAH2026 codebase — RoadSegFormer (src/models/segformer.py), RoadGraphBuilder (src/graph/builder.py), ResilienceAnalyser (src/analysis/resilience.py), GatekeeperAnalyser (src/analysis/gatekeeper.py), NetworkSimulator (src/analysis/simulator.py), GraphService (src/services/graph_service.py), and the 7-stage Celery pipeline (src/workers/tasks.py) — as described in the Route Resilience Intelligence Platform Review Paper submitted for ISRO BAH 2026."));

const doc = buildDoc(body, "Route Resilience Intelligence Platform — ER Diagram Document");
Packer.toBuffer(doc).then(b => { fs.writeFileSync("/home/jitendra-gupta/Desktop/BAH2026/ER_Diagram_Document.docx", b); console.log("ER doc written."); });