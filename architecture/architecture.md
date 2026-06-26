# Road Resilience Architecture Overview

This document provides a high-level overview of the Road Resilience system built for the ISRO BAH 2026. The system evaluates the resilience of Bengaluru's road infrastructure to disasters by extracting road networks from satellite imagery, analyzing them topologically, and surfacing insights through a dashboard.

## System Pipeline

The system is composed of several independent modules that act sequentially as a pipeline, alongside web and API layers for interaction.

1. **Ingestion**: Retrieves satellite imagery (Sentinel-2) and elevation data (Bhuvan DEM).
2. **Preprocessing**: Tiles imagery and prepares masks for AI models.
3. **Models**: Uses a fine-tuned SegFormer-B2 (AI) to segment roads from satellite images.
4. **Postprocessing**: Converts AI predictions into connected topological components (skeletonisation, MST healing).
5. **Graph**: Builds a mathematical graph (NetworkX) and assigns weights based on flood risk (DEM data).
6. **Analysis**: Computes resilience metrics (Fiedler value, centrality) and runs network destruction simulations.
7. **API / Workers**: Serves graph data via REST/WebSockets (FastAPI) and handles background processing (Celery).
8. **Frontend**: Interactive React/Vite dashboard to visualize the data.

## Module Documentation

Detailed architecture for each module is available in the following sub-documents:

*   [Ingestion Module](./ingestion.md)
*   [Preprocessing Module](./preprocessing.md)
*   [Models Module (AI)](./models.md)
*   [Postprocessing Module](./postprocessing.md)
*   [Graph Module](./graph.md)
*   [Analysis Module](./analysis.md)
*   [API & Workers Module](./api.md)
*   [Frontend Module](./frontend.md)
