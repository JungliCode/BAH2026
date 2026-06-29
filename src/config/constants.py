"""
src/config/constants.py
=======================
Immutable project-wide constants.
These are NOT user-configurable — for user config use settings.py.
"""

from __future__ import annotations

from typing import Final

# ── Bengaluru Geographic Constants ────────────────────────────────────────────
BENGALURU_BBOX: Final[tuple[float, float, float, float]] = (
    77.3794,   # west
    12.7342,   # south
    77.8431,   # east
    13.1827,   # north
)
BENGALURU_PLACE_NAME: Final[str] = "Bengaluru, Karnataka, India"
BENGALURU_CRS_EPSG: Final[int] = 32643           # UTM zone 43N for metric calculations
WGS84_EPSG: Final[int] = 4326

# ── Tile / Image Constants ─────────────────────────────────────────────────────
TILE_SIZE: Final[int] = 512                       # pixels — must be power of 2
TILE_OVERLAP: Final[int] = 64                     # px overlap between adjacent tiles
TILE_STRIDE: Final[int] = TILE_SIZE - TILE_OVERLAP

# ── Sentinel-2 Band Configuration ─────────────────────────────────────────────
# We use RGB + NIR for road detection (Bands 4, 3, 2, 8)
S2_BANDS: Final[list[str]] = ["B04", "B03", "B02", "B08"]
S2_RESOLUTION_M: Final[int] = 10
S2_MAX_CLOUD_COVER: Final[float] = 80.0          # % — INTENTIONALLY HIGH: We need cloudy scenes to train occlusion-robustness

# Monsoon-aware: pre-monsoon (Jan-May) + post-monsoon (Oct-Dec) date ranges
S2_PRE_MONSOON_MONTHS: Final[list[int]] = [1, 2, 3, 4, 5]
S2_POST_MONSOON_MONTHS: Final[list[int]] = [10, 11, 12]

# ── Model Constants ────────────────────────────────────────────────────────────
MODEL_NAME: Final[str] = "nvidia/segformer-b2-finetuned-ade-512-512"
MODEL_NUM_LABELS: Final[int] = 2                  # road / non-road
MODEL_ID2LABEL: Final[dict[int, str]] = {0: "non-road", 1: "road"}
MODEL_LABEL2ID: Final[dict[str, int]] = {"non-road": 0, "road": 1}

# Phase 1 — pretrain on DeepGlobe (global diversity)
PHASE1_EPOCHS: Final[int] = 30
PHASE1_LR: Final[float] = 6e-5
PHASE1_BATCH_SIZE: Final[int] = 8

# Phase 2 — fine-tune on India-specific data
PHASE2_EPOCHS: Final[int] = 20
PHASE2_LR: Final[float] = 2e-5
PHASE2_BATCH_SIZE: Final[int] = 4

# ── Loss Function Weights ──────────────────────────────────────────────────────
DICE_LOSS_WEIGHT: Final[float] = 0.6
BCE_LOSS_WEIGHT: Final[float] = 0.4

# ── Postprocessing Constants ──────────────────────────────────────────────────
BINARISE_THRESHOLD: Final[float] = 0.5
MORPH_KERNEL_SIZE: Final[int] = 3
SKELETON_MIN_BRANCH_LENGTH: Final[int] = 10       # pixels — prune tiny stubs
MST_MAX_GAP_PIXELS: Final[int] = 50              # max gap to attempt MST heal

# ── Graph / Network Constants ──────────────────────────────────────────────────
GRAPH_CRS: Final[str] = f"EPSG:{WGS84_EPSG}"
DEFAULT_ROAD_WIDTH_M: Final[float] = 7.0          # fallback if not in OSM
DEM_FLOOD_ELEVATION_M: Final[float] = 920.0       # Bengaluru mean elevation (m)
FLOOD_RISK_WEIGHT_MULTIPLIER: Final[float] = 3.0  # edge weight ×3 if flood-prone

# ── Analysis Constants ────────────────────────────────────────────────────────
BETWEENNESS_NORMALIZED: Final[bool] = True
CLOSENESS_NORMALIZED: Final[bool] = True
EIGENVECTOR_MAX_ITER: Final[int] = 1000
CRITICALITY_TOP_N: Final[int] = 50
FIEDLER_WARN_THRESHOLD: Final[float] = 0.01       # alert if algebraic connectivity falls below

# ── Data Source URLs ──────────────────────────────────────────────────────────
OSM_NETWORK_TYPE: Final[str] = "drive"            # osmnx parameter
DEEPGLOBE_KAGGLE_DATASET: Final[str] = "balraj98/deepglobe-road-extraction-dataset"
SPACENET_S3_BUCKET: Final[str] = "spacenet-dataset"

# ── API Constants ─────────────────────────────────────────────────────────────
API_V1_PREFIX: Final[str] = "/api/v1"
WEBSOCKET_HEARTBEAT_INTERVAL: Final[int] = 30     # seconds
MAX_GEOJSON_FEATURES_PER_RESPONSE: Final[int] = 5000

# ── Logging ───────────────────────────────────────────────────────────────────
LOG_FORMAT: Final[str] = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
LOG_DATE_FORMAT: Final[str] = "%Y-%m-%d %H:%M:%S"
MAX_LOG_FILE_SIZE_MB: Final[int] = 100
LOG_BACKUP_COUNT: Final[int] = 5
