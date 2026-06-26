"""
src/api/routers/pipeline_router.py
=====================================
REST endpoints for triggering and monitoring pipeline stages.

Endpoints:
  POST /api/v1/pipeline/run/{stage}  — queue a pipeline stage as a Celery task
  GET  /api/v1/pipeline/status/{task_id} — poll Celery task status
  GET  /api/v1/pipeline/stages       — list all stages and their last run status
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel

from src.workers.celery_app import celery_app
from src.utils.logger import get_logger

log = get_logger(__name__, component="pipeline_router")

router = APIRouter(prefix="/pipeline", tags=["Pipeline"])


VALID_STAGES = {
    1: "src.workers.tasks.run_ingest",
    2: "src.workers.tasks.run_preprocess",
    3: "src.workers.tasks.run_train",
    4: "src.workers.tasks.run_predict",
    5: "src.workers.tasks.run_postprocess",
    6: "src.workers.tasks.run_graph",
    7: "src.workers.tasks.run_analyse",
}

STAGE_NAMES = {
    1: "Data Ingestion",
    2: "Preprocessing",
    3: "Model Training",
    4: "Inference / Prediction",
    5: "Post-processing",
    6: "Graph Construction",
    7: "Analysis & Export",
}


class PipelineRunResponse(BaseModel):
    stage: int
    stage_name: str
    task_id: str
    status: str


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    result: dict | None = None
    error: str | None = None


@router.post("/run/{stage}", response_model=PipelineRunResponse)
async def run_pipeline_stage(
    stage: int = Path(..., ge=1, le=7, description="Pipeline stage number 1-7"),
) -> PipelineRunResponse:
    """
    Queue a pipeline stage to run asynchronously via Celery.
    Returns the task_id for polling.
    """
    if stage not in VALID_STAGES:
        raise HTTPException(400, f"Stage must be 1-7, got {stage}")

    task_name = VALID_STAGES[stage]
    log.info("queuing_pipeline_stage", stage=stage, task=task_name)

    try:
        result = celery_app.send_task(task_name, queue="pipeline")
        return PipelineRunResponse(
            stage=stage,
            stage_name=STAGE_NAMES[stage],
            task_id=result.id,
            status="queued",
        )
    except Exception as exc:
        log.error("pipeline_queue_error", stage=stage, error=str(exc))
        raise HTTPException(500, f"Failed to queue stage {stage}: {exc}")


@router.get("/status/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str) -> TaskStatusResponse:
    """Poll the status of a queued pipeline task."""
    result = celery_app.AsyncResult(task_id)
    return TaskStatusResponse(
        task_id=task_id,
        status=result.status,
        result=result.result if result.successful() else None,
        error=str(result.result) if result.failed() else None,
    )


@router.get("/stages")
async def list_stages() -> dict:
    """Return all pipeline stages with descriptions."""
    return {
        "stages": [
            {"stage": k, "name": v, "task": VALID_STAGES[k]}
            for k, v in STAGE_NAMES.items()
        ]
    }
