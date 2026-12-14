import React from 'react';
import { MapContainer, ImageOverlay, GeoJSON, LayerGroup, LayersControl, CircleMarker, Circle, Polyline, Popup, Polygon } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { useGraphGeoJSON } from '@/api/graph.api';
import { useAppStore } from '@/store/appStore';
import type { SimulationResult } from '@/store/appStore';

interface Props {
  imageUrl: string;
  bounds: [[number, number], [number, number]];
  sessionId: string;
  graphReady?: boolean;
  gatekeeperData?: any;
  onAblateNode?: (nodeId: string) => void;
}

/**
 * Node IDs in Cartesian mode are stored as "{lat:.6f},{lon:.6f}"
 * where lat = (image_height - pixel_y) and lon = pixel_x.
 * This maps 1-to-1 with Leaflet CRS.Simple [lat, lng] = [y, x].
 */
function parseNodePos(nodeId: string): [number, number] | null {
  const parts = nodeId.split(',');
  if (parts.length < 2) return null;
  const lat = parseFloat(parts[0]);
  const lon = parseFloat(parts[1]);
  if (isNaN(lat) || isNaN(lon)) return null;
  return [lat, lon];
}

function centroid(positions: [number, number][]): [number, number] {
  if (!positions.length) return [0, 0];
  const lat = positions.reduce((a, p) => a + p[0], 0) / positions.length;
  const lon = positions.reduce((a, p) => a + p[1], 0) / positions.length;
  return [lat, lon];
}

function maxRadius(center: [number, number], positions: [number, number][]): number {
  if (!positions.length) return 50;
  return Math.max(30, ...positions.map(p => Math.hypot(p[0] - center[0], p[1] - center[1])));
}

function SimulationOverlay({ result, bounds }: { result: SimulationResult, bounds: [[number, number], [number, number]] }) {
  const ablatedPos = parseNodePos(result.removed);

  const disconnectedPositions: [number, number][] = result.disconnected_nodes
    .map(parseNodePos)
    .filter((p): p is [number, number] => p !== null)
    .slice(0, 300);

  const impactCenter = disconnectedPositions.length > 0
    ? centroid(disconnectedPositions)
    : ablatedPos ?? [0, 0];

  const impactRadius = disconnectedPositions.length > 0
    ? maxRadius(impactCenter, disconnectedPositions)
    : 0;

  const reroutingPaths: [number, number][][] = result.rerouting_paths
    ? Object.values(result.rerouting_paths as Record<string, [number, number][]>)
    : [];

  // Create a giant outer square for the mask, and cut out the image bounds as a hole
  const outerRing = [[-100000, -100000], [100000, -100000], [100000, 100000], [-100000, 100000]] as [number, number][];
  const innerHole = [
    [bounds[0][0], bounds[0][1]], 
    [bounds[1][0], bounds[0][1]], 
    [bounds[1][0], bounds[1][1]], 
    [bounds[0][0], bounds[1][1]]
  ] as [number, number][];

  return (
    <>
      {/* Impact Zone Shading */}
      {impactRadius > 0 && (
        <Circle
          center={impactCenter}
          radius={impactRadius}
          pathOptions={{ color: '#ef4444', fillColor: '#ef4444', fillOpacity: 0.12, weight: 1.5, dashArray: '6 4' }}
        />
      )}

      {/* Disconnected / Affected Nodes */}
      {disconnectedPositions.map((pos, i) => (
        <CircleMarker
          key={`disc-${i}`}
          center={pos}
          radius={4}
          pathOptions={{ color: '#f97316', fillColor: '#f97316', fillOpacity: 0.75, weight: 1 }}
        >
          <Popup>
            <div style={{ fontSize: '11px', fontFamily: 'monospace' }}>
              <strong style={{ color: '#f97316' }}>⚠ Disconnected Node</strong><br />
              Pixel ≈ ({Math.round(pos[1])}, {Math.round(pos[0])})
            </div>
          </Popup>
        </CircleMarker>
      ))}

      {/* Ablated Node — bright red large dot */}
      {ablatedPos && (
        <CircleMarker
          center={ablatedPos}
          radius={12}
          pathOptions={{ color: '#ef4444', fillColor: '#ef4444', fillOpacity: 0.95, weight: 3 }}
        >
          <Popup>
            <div style={{ fontSize: '11px', fontFamily: 'monospace' }}>
              <strong style={{ color: '#ef4444' }}>✕ Ablated Node</strong><br />
              {result.removed.substring(0, 20)}...<br />
              Components: {result.n_components_before} → {result.n_components_after}<br />
              Fiedler drop: {(result.fiedler_drop * 100).toFixed(2)}%<br />
              Disconnected: {result.disconnected_nodes.length} nodes
            </div>
          </Popup>
        </CircleMarker>
      )}

      {/* Rerouting / Bypass Paths */}
      {reroutingPaths.map((path, i) => (
        <Polyline
          key={`reroute-${i}`}
          positions={path as [number, number][]}
          pathOptions={{ color: '#10b981', weight: 3, dashArray: '6 9', opacity: 0.9 }}
        />
      ))}

      {/* White mask rendered LAST (topmost SVG layer) — clips everything outside image bounds */}
      <Polygon
        positions={[outerRing, innerHole]}
        pathOptions={{ fillColor: '#fff', fillOpacity: 1, stroke: false, interactive: false }}
      />
    </>
  );
}

export default function LocalImageCanvas({ imageUrl, bounds, sessionId, graphReady = true, gatekeeperData, onAblateNode }: Props) {
  const { data: geojsonData } = useGraphGeoJSON(graphReady, sessionId);
  const simulationResult = useAppStore(s => s.simulationResult);

  return (
    <div style={{ flex: 1, position: 'relative', overflow: 'hidden', display: 'flex', flexDirection: 'column', height: '100%' }}>

      {/* Legend */}
      {simulationResult && (
        <div style={{
          position: 'absolute', bottom: 12, left: 12, zIndex: 1000,
          background: 'rgba(0,0,0,0.85)', borderRadius: '8px', padding: '8px 12px',
          fontSize: '10px', fontFamily: 'monospace', color: 'white',
          display: 'flex', flexDirection: 'column', gap: '4px',
          border: '1px solid rgba(239,68,68,0.4)', backdropFilter: 'blur(4px)'
        }}>
          <div style={{ fontWeight: 700, color: '#ef4444', marginBottom: '2px' }}>⚡ Ablation Results</div>
          <div><span style={{ color: '#ef4444' }}>●</span> Ablated (removed) node</div>
          <div><span style={{ color: '#f97316' }}>●</span> {simulationResult.disconnected_nodes.length} disconnected nodes</div>
          <div><span style={{ color: 'rgba(239,68,68,0.5)' }}>◌</span> Impact radius zone</div>
          {reroutingCount(simulationResult) > 0 && (
            <div><span style={{ color: '#10b981' }}>━ ━</span> Bypass reroute paths</div>
          )}
        </div>
      )}

      <MapContainer
        crs={L.CRS.Simple}
        bounds={bounds}
        style={{ width: '100%', height: '100%', background: '#fff' }}
        className={simulationResult ? 'map-ablation-active' : ''}
        zoomControl={true}
        attributionControl={false}
      >
        <ImageOverlay url={imageUrl} bounds={bounds} />

        <LayersControl position="topright">
          {geojsonData && (
            <LayersControl.Overlay checked name="Road Skeleton">
              <LayerGroup>
                <GeoJSON
                  key={`geojson-${geojsonData.features?.length || 0}-${simulationResult ? 'ablated' : 'normal'}`}
                  data={geojsonData}
                  style={(feature: any) => {
                    const w = feature?.properties?.weight || 0;
                    const color = w > 400 ? '#ef4444' : w > 200 ? '#f97316' : w > 100 ? '#eab308' : '#0ea5e9';
                    if (simulationResult) {
                      // Dim the road network so ablation overlays pop out
                      return { color, weight: w > 200 ? 2 : 1, opacity: 0.2 };
                    }
                    return { color, weight: w > 200 ? 3 : 2, opacity: 0.85 };
                  }}
                />
              </LayerGroup>
            </LayersControl.Overlay>
          )}
        </LayersControl>

        {useAppStore(s => s.ablationMode) && !simulationResult && gatekeeperData?.nodes?.map((node: any, index: number) => {
          const pos = parseNodePos(node.node_id);
          if (!pos) return null;
          return (
            <CircleMarker 
              key={node.node_id}
              center={pos} 
              radius={12} 
              pathOptions={{ color: '#fff', weight: 3, fillColor: '#ef4444', fillOpacity: 1 }}
            >
              <Popup autoPan={false}>
                <div style={{ textAlign: 'center', padding: '4px' }}>
                  <div style={{ fontSize: '12px', fontWeight: 'bold', color: 'var(--red)', marginBottom: '4px', textTransform: 'uppercase' }}>Target Identified</div>
                  <div style={{ fontSize: '11px', color: '#333', marginBottom: '8px', fontWeight: 600 }}>Rank #{index + 1} Bottleneck</div>
                  <button 
                    onClick={(e) => {
                      e.stopPropagation();
                      onAblateNode?.(node.node_id);
                    }}
                    style={{ background: 'var(--red)', color: 'white', border: 'none', padding: '8px 16px', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold', fontSize: '11px', width: '100%' }}
                  >
                    DETONATE / DESTROY
                  </button>
                </div>
              </Popup>
            </CircleMarker>
          );
        })}

        {/* Simulation visuals rendered outside LayersControl so they always show */}
        {simulationResult && <SimulationOverlay result={simulationResult} bounds={bounds} />}

      </MapContainer>
    </div>
  );
}

function reroutingCount(result: SimulationResult): number {
  return result.rerouting_paths ? Object.keys(result.rerouting_paths).length : 0;
}
