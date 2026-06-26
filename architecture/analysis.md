# Analysis Module

## Purpose
The Analysis module calculates the core resilience metrics of the road network and simulates the impact of disasters.

## Key Responsibilities
*   **Resilience Scoring**: Calculates the Fiedler value ($\lambda_2$ of the Laplacian matrix) to represent network algebraic connectivity—a single number summarizing robustness.
*   **Centrality Assessment**: Identifies critical "gatekeeper" nodes (intersections) using Betweenness Centrality.
*   **Disaster Simulation**: Simulates node/edge failures (e.g., a flooded intersection) and instantly recalculates the Fiedler drop, connectivity ratio, and path rerouting impacts.

## Integration
This module queries the graph state from the **Graph** module. Its analytics and simulation engines are exposed to the user interface via the **API** module (specifically through WebSockets for live simulation).
