"""
src/config/settings.py
======================
Pydantic BaseSettings — typed, validated environment configuration.
All env vars are sourced from the .env file or the process environment.
Import the singleton `settings` object wherever config is needed.

Usage:
    from src.config.settings import settings
    print(settings.data_root)
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Central configuration object.
    All values are read from environment variables or .env file.
    Types are enforced — wrong type raises a clear validation error at startup.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App Identity ────────────────────────────────────────────────────────────
    app_env: Literal["development", "staging", "production"] = "development"
    app_name: str = "road-resilience"
    app_version: str = "1.0.0"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    secret_key: str = "dev-secret-change-in-production"

    # ── Paths ──────────────────────────────────────────────────────────────────
    data_root: Path = Path("data/road-resilience")
    checkpoints_dir: Path = Path("data/road-resilience/checkpoints")
    outputs_dir: Path = Path("data/road-resilience/outputs")
    logs_dir: Path = Path("data/road-resilience/logs")
    hf_cache_dir: Path = Path("data/road-resilience/hf_cache")

    # ── Copernicus / Sentinel-2 ────────────────────────────────────────────────
    copernicus_user: str = ""
    copernicus_password: str = ""
    sentinel_api_url: str = "https://catalogue.dataspace.copernicus.eu/odata/v1"

    # ── Kaggle ─────────────────────────────────────────────────────────────────
    kaggle_username: str = ""
    kaggle_key: str = ""

    # ── Bhuvan DEM ─────────────────────────────────────────────────────────────
    bhuvan_user: str = ""
    bhuvan_password: str = ""
    bhuvan_base_url: str = "https://bhuvan-app3.nrsc.gov.in/bhuvan/wms"

    # ── HuggingFace ────────────────────────────────────────────────────────────
    huggingface_token: str = ""

    # ── FastAPI ────────────────────────────────────────────────────────────────
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_workers: int = 4
    api_reload: bool = True
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # ── Database ───────────────────────────────────────────────────────────────
    database_url: str = "sqlite+aiosqlite:///./road_resilience.db"

    # ── Redis ──────────────────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 3600

    # ── Celery ─────────────────────────────────────────────────────────────────
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # ── Model ──────────────────────────────────────────────────────────────────
    model_name: str = "nvidia/segformer-b2-finetuned-ade-512-512"
    tile_size: int = 512
    inference_batch_size: int = 8
    confidence_threshold: float = 0.5
    device: Literal["cpu", "cuda", "mps"] = "cpu"

    # ── Bengaluru AOI ──────────────────────────────────────────────────────────
    bengaluru_bbox_north: float = 13.1827
    bengaluru_bbox_south: float = 12.7342
    bengaluru_bbox_east: float = 77.8431
    bengaluru_bbox_west: float = 77.3794

    # ── Graph Analysis ─────────────────────────────────────────────────────────
    flood_risk_threshold: float = 0.3
    criticality_top_n: int = 50
    fiedler_warn_threshold: float = 0.01

    # ── Streamlit ──────────────────────────────────────────────────────────────
    streamlit_port: int = 8501

    # ── OSM / Overpass ─────────────────────────────────────────────────────────
    overpass_urls: list[str] = [
        "https://overpass.openstreetmap.fr/api/interpreter",
        "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
        "https://overpass.private.coffee/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://overpass-api.de/api/interpreter",
    ]
    overpass_rate_limit: bool = False

    # ── Monitoring ─────────────────────────────────────────────────────────────
    sentry_dsn: str = ""
    prometheus_port: int = 9090

    # ── Computed / Derived ─────────────────────────────────────────────────────
    @property
    def raw_data_dir(self) -> Path:
        return self.data_root / "raw"

    @property
    def processed_data_dir(self) -> Path:
        return self.data_root / "processed"

    @property
    def bengaluru_bbox(self) -> tuple[float, float, float, float]:
        """(west, south, east, north) — EPSG:4326 order for most geo libs."""
        return (
            self.bengaluru_bbox_west,
            self.bengaluru_bbox_south,
            self.bengaluru_bbox_east,
            self.bengaluru_bbox_north,
        )

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    # ── Validators ─────────────────────────────────────────────────────────────
    @field_validator("tile_size")
    @classmethod
    def tile_size_must_be_power_of_two(cls, v: int) -> int:
        if v & (v - 1) != 0:
            raise ValueError(f"TILE_SIZE must be a power of 2, got {v}")
        return v

    @field_validator("confidence_threshold", "flood_risk_threshold")
    @classmethod
    def must_be_unit_interval(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError(f"Threshold must be in [0, 1], got {v}")
        return v

    @model_validator(mode="after")
    def ensure_dirs_exist(self) -> "Settings":
        """Create required directories if they don't exist."""
        for path in [
            self.data_root,
            self.raw_data_dir,
            self.processed_data_dir,
            self.checkpoints_dir,
            self.outputs_dir,
            self.logs_dir,
            self.hf_cache_dir,
        ]:
            path.mkdir(parents=True, exist_ok=True)
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return the cached settings singleton.
    Use this in FastAPI dependency injection:
        Depends(get_settings)
    """
    return Settings()


# Convenience singleton for direct imports
settings: Settings = get_settings()
