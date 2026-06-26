# API & Workers Module

## Purpose
This module forms the backend serving layer, connecting the heavy Python graph/analysis logic with the frontend dashboard and handling long-running background tasks.

## Key Responsibilities
*   **REST API**: Built with FastAPI, providing standard HTTP endpoints for fetching graph statistics, GeoJSON layers, and triggering pipeline stages.
*   **WebSockets**: Provides low-latency, bi-directional communication for live simulation alerts (e.g., clicking a node in the UI and instantly streaming back the cascade impact).
*   **Asynchronous Workers**: Uses Celery (and Redis/RabbitMQ) to offload heavy graph recalculations and multi-stage pipeline orchestration (Stages 1 through 7) so the API remains responsive.
*   **Graph Service**: Implements a singleton pattern in memory to serve graph queries with sub-millisecond latency.

## Integration
Sits between the core analytical Python backend (**Graph**, **Analysis**, **Pipeline**) and the **Frontend** dashboard.
