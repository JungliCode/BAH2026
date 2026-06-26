# Frontend Module

## Purpose
The Frontend module provides the interactive, visual interface for disaster management officials to interact with the Road Resilience system.

## Key Responsibilities
*   **GIS Dashboard**: Implements a dark, glassmorphic UI using React and Vite.
*   **Map Visualization**: Integrates `react-leaflet` to render the road network, criticality heatmaps, and simulated flood zones over interactive map tiles.
*   **Real-time Reactivity**: Subscribes to backend WebSockets. When a user clicks to simulate an intersection failure, the UI updates routing and metrics instantly without page reloads.
*   **Metrics Display**: Uses `recharts` to render real-time charts of resilience metrics (Fiedler value, connectivity ratio).

## Integration
This module is fully decoupled from the Python pipeline and interacts exclusively via the REST and WebSocket endpoints provided by the **API** module.
