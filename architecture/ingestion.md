# Ingestion Module

## Purpose
The Ingestion module is responsible for fetching, validating, and standardizing all external data required by the pipeline. 

## Key Responsibilities
*   **Satellite Imagery**: Downloads Sentinel-2 L2A optical imagery. It handles multi-temporal stacking (e.g., pre- and post-monsoon) to fill in cloud gaps.
*   **Elevation Data**: Integrates Bhuvan DEM (Digital Elevation Model) from NRSC for flood vulnerability assessments.
*   **Ground Truth / Training Data**: Fetches OpenStreetMap (OSM) vector data and DeepGlobe datasets for training the AI models.

## Integration
This is the entry point of the data pipeline. Output from this module is saved in standard geospatial formats (GeoTIFF, GeoJSON) into the `data/` directory, which is then consumed by the **Preprocessing** module.
