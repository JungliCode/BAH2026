"""
src/workers/celery_app.py
==========================
Celery application setup.

Queues:
  • pipeline  — long-running data pipeline stages (ingest, train, etc.)
  • analysis  — graph analysis tasks (centrality, simulation)
  • default   — miscellaneous background tasks

All tasks report progress via WebSocket broadcasts.
"""

from __future__ import annotations

from celery import Celery

from src.config.settings import settings

celery_app = Celery(
    "road_resilience",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "src.workers.tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,          # ack only after task completes (safer)
    worker_prefetch_multiplier=1,  # process one task at a time per worker
    task_routes={
        "src.workers.tasks.run_ingest": {"queue": "pipeline"},
        "src.workers.tasks.run_preprocess": {"queue": "pipeline"},
        "src.workers.tasks.run_train": {"queue": "pipeline"},
        "src.workers.tasks.run_predict": {"queue": "pipeline"},
        "src.workers.tasks.run_postprocess": {"queue": "pipeline"},
        "src.workers.tasks.run_graph": {"queue": "pipeline"},
        "src.workers.tasks.run_analyse": {"queue": "analysis"},
    },
    beat_schedule={
        # Nightly data freshness check (OSM delta)
        "nightly-osm-delta": {
            "task": "src.workers.tasks.run_osm_delta_check",
            "schedule": 86400,   # every 24 hours
        },
    },
)
