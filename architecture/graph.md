# Graph Module

## Purpose
The Graph module translates the vector road network into a mathematical graph (nodes and edges) to enable routing, centrality, and resilience calculations.

## Key Responsibilities
*   **Graph Construction**: Uses NetworkX to build a topological representation of intersections (nodes) and road segments (edges).
*   **Flood Risk Weighting**: Integrates Bhuvan DEM elevation data. Low-elevation road segments are assigned higher impedance weights, enabling the system to route around flood-prone areas.
*   **Validation & Serialization**: Validates network integrity (e.g., ensuring a single giant component exists) and serializes the graph to disk for fast API retrieval.

## Integration
Consumes vector data from **Postprocessing** and elevation data from **Ingestion**. The constructed graph is served via the **API** and utilized extensively by the **Analysis** module.
