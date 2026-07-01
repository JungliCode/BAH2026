import React, { useState, useEffect } from 'react';
import { MapContainer, TileLayer, Popup, LayersControl, LayerGroup, GeoJSON, useMapEvents, useMap, ZoomControl, CircleMarker, Circle, Polyline, Marker } from 'react-leaflet';
import L from 'leaflet';
import { useAppStore } from '@/store/appStore';
import { useRealtimeExtraction, useShortestPath } from '@/api/graph.api';
import { useSimulateNode, useGatekeeperNodes } from '@/api/analysis.api';
import { api } from '@/api/client';
import 'leaflet/dist/leaflet.css';
import '@/components/shared/shared.css';

const pinSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="#ef4444" width="36px" height="36px" style="position: absolute; z-index: 2; transform: translate(-18px, -36px); filter: drop-shadow(0px 4px 4px rgba(0,0,0,0.6));"><path d="M12 0C7.58 0 4 3.58 4 8c0 5.25 8 16 8 16s8-10.75 8-16c0-4.42-3.58-8-8-8zm0 11.5c-1.93 0-3.5-1.57-3.5-3.5S10.07 4.5 12 4.5s3.5 1.57 3.5 3.5-1.57 3.5-3.5 3.5z"/></svg>`;
const dotHtml = `<div style="position: absolute; z-index: 1; top: -6px; left: -6px; width: 12px; height: 12px; background: #ef4444; border: 2px solid white; border-radius: 50%; box-shadow: 0 2px 4px rgba(0,0,0,0.5);"></div>`;

const pinIconNormal = new L.DivIcon({
  className: 'custom-pin',
  html: `<div style="position: relative;">${dotHtml}${pinSvg}</div>`,
  iconSize: [0, 0],
  iconAnchor: [0, 0],
});

const pinIconDragging = new L.DivIcon({
  className: 'custom-pin',
  html: `<div style="position: relative; top: -10px;">${pinSvg}</div>`,
  iconSize: [0, 0],
  iconAnchor: [0, 0],
});

function MapEventHandler({ setCurrentViewBbox }: { setCurrentViewBbox: (bbox: string) => void }) {
  const map = useMap();
  const targetLocation = useAppStore(s => s.targetLocation);
  
  useEffect(() => {
    setCurrentViewBbox(map.getBounds().toBBoxString());
    const t = setTimeout(() => {
      map.invalidateSize();
    }, 250);
    return () => clearTimeout(t);
  }, [map, setCurrentViewBbox]);

  useEffect(() => {
    if (targetLocation) {
      map.flyTo(targetLocation, 16, { duration: 1.5 });
    }
  }, [targetLocation, map]);

  const ablationMode = useAppStore(s => s.ablationMode);
  const setAblationNode = useAppStore(s => s.setAblationNode);
  const setSimulationResult = useAppStore(s => s.setSimulationResult);
  const setAblationMode = useAppStore(s => s.setAblationMode);
  const simulateNodeMutation = useSimulateNode();
  
  const routingMode = useAppStore(s => s.routingMode);
  const routingOrigin = useAppStore(s => s.routingOrigin);
  const routingDest = useAppStore(s => s.routingDest);
  const setRoutingOrigin = useAppStore(s => s.setRoutingOrigin);
  const setRoutingDest = useAppStore(s => s.setRoutingDest);

  useMapEvents({
    moveend: () => {
      setCurrentViewBbox(map.getBounds().toBBoxString());
    },
    click: async (e) => {
      if (ablationMode) {
        try {
          const res = await api.get('/graph/nearest', { params: { lat: e.latlng.lat, lon: e.latlng.lng } });
          const nearestNode = res.data;
          setAblationNode(nearestNode);
          simulateNodeMutation.mutate(
            { node_id: nearestNode.node_id, scenario: 'flood' },
            { onSuccess: (res) => { setSimulationResult(res); setAblationMode(false); } }
          );
        } catch (err) {
          console.error("Failed to find nearest node", err);
        }
      } else if (routingMode) {
        try {
          const res = await api.get('/graph/nearest', { params: { lat: e.latlng.lat, lon: e.latlng.lng } });
          const nearestNode = res.data;
          if (!routingOrigin) {
            setRoutingOrigin(nearestNode);
          } else if (!routingDest) {
            setRoutingDest(nearestNode);
          }
        } catch (err) {
          console.error("Failed to find nearest node", err);
        }
      }
    }
  });
  return null;
}

function DraggableTargetPin() {
  const targetLocation = useAppStore(s => s.targetLocation);
  const setTargetLocation = useAppStore(s => s.setTargetLocation);
  const [isDragging, setIsDragging] = useState(false);
  const [position, setPosition] = useState<[number, number] | null>(targetLocation as [number, number] | null);
  const markerRef = React.useRef<any>(null);

  useEffect(() => {
    if (!isDragging && targetLocation) {
      setPosition(targetLocation as [number, number]);
    }
  }, [targetLocation, isDragging]);

  if (!position) return null;

  return (
    <Marker 
      ref={markerRef}
      position={position} 
      icon={isDragging ? pinIconDragging : pinIconNormal}
      draggable={true}
      eventHandlers={{
        dblclick: () => {
          setTargetLocation(null);
        },
        dragstart: () => setIsDragging(true),
        drag: (e) => {
          const marker = e.target;
          const pos = marker.getLatLng();
          setTargetLocation([pos.lat, pos.lng]);
        },
        dragend: (e) => {
          setIsDragging(false);
          const marker = e.target;
          const pos = marker.getLatLng();
          setTargetLocation([pos.lat, pos.lng]);
          setPosition([pos.lat, pos.lng]);
        }
      }}
    />
  );
}

export default function MapCanvas() {
  const setExtractionStatus = useAppStore(s => s.setExtractionStatus);
  const addExtractionLog = useAppStore(s => s.addExtractionLog);
  const clearExtractionLogs = useAppStore(s => s.clearExtractionLogs);
  const ablationMode = useAppStore(s => s.ablationMode);
  const ablationNode = useAppStore(s => s.ablationNode);
  const simulationResult = useAppStore(s => s.simulationResult);
  const setSimulationResult = useAppStore(s => s.setSimulationResult);
  const setAblationMode = useAppStore(s => s.setAblationMode);
  const analyzeBbox = useAppStore(s => s.analyzeBbox);
  const setAnalyzeBbox = useAppStore(s => s.setAnalyzeBbox);
  const setAblationNode = useAppStore(s => s.setAblationNode);
  const extractionStatus = useAppStore(s => s.extractionStatus);

  const routingMode = useAppStore(s => s.routingMode);
  const routingOrigin = useAppStore(s => s.routingOrigin);
  const routingDest = useAppStore(s => s.routingDest);
  const setRoutingOrigin = useAppStore(s => s.setRoutingOrigin);
  const setRoutingDest = useAppStore(s => s.setRoutingDest);

  const simulateNodeMutation = useSimulateNode();

  const [currentViewBbox, setCurrentViewBbox] = useState<string | null>(null);
  
  const { data: geojsonData, isFetching, isSuccess, isError } = useRealtimeExtraction(analyzeBbox);
  const { data: gatekeeperData } = useGatekeeperNodes(5, analyzeBbox, extractionStatus === 'success');
  const { data: shortestPath, isError: isPathError } = useShortestPath(routingOrigin?.node_id, routingDest?.node_id);
  const { data: reroutedPath, isError: isRerouteError } = useShortestPath(routingOrigin?.node_id, routingDest?.node_id, ablationNode?.node_id);

  useEffect(() => {
    if (isFetching) {
      setExtractionStatus('running');
      addExtractionLog('Initializing SegFormer model...');
      addExtractionLog(`Target BBox: ${analyzeBbox}`);
      
      const timeouts = [
        setTimeout(() => addExtractionLog('Fetching satellite imagery...'), 300),
        setTimeout(() => addExtractionLog('Preprocessing image tiles...'), 600),
        setTimeout(() => addExtractionLog('Running SegFormer inference...'), 1100),
        setTimeout(() => addExtractionLog('Generating semantic masks...'), 1600),
        setTimeout(() => addExtractionLog('Applying topological healing...'), 1900),
        setTimeout(() => addExtractionLog('Extracting road skeletons...'), 2200),
        setTimeout(() => addExtractionLog('Constructing routable graph...'), 2500)
      ];

      return () => timeouts.forEach(clearTimeout);
    } else if (isSuccess && geojsonData) {
      setExtractionStatus('success');
      addExtractionLog(`SUCCESS: Extracted ${geojsonData.features.length} topological road segments.`);
    } else if (isError) {
      setExtractionStatus('error');
      addExtractionLog(`ERROR: Network failed or connection refused.`);
    }
  }, [isFetching, isSuccess, isError, geojsonData, analyzeBbox, setExtractionStatus, addExtractionLog]);



  const handleAnalyzeClick = () => {
    clearExtractionLogs();
    setAnalyzeBbox(currentViewBbox);
  };

  const handleExecuteAblation = () => {
    if (!ablationNode) return;
    simulateNodeMutation.mutate(
      { node_id: ablationNode.node_id, scenario: 'flood' },
      {
        onSuccess: (res) => {
          setSimulationResult(res);
          setAblationMode(false);
        }
      }
    );
  };



  return (
    <div style={{ flex: 1, position: 'relative', overflow: 'hidden', display: 'flex', flexDirection: 'column', height: '100%' }}>
      
      <MapContainer 
        center={[12.9716, 77.5946]} 
        zoom={14} 
        style={{ width: '100%', height: '100%', background: 'var(--bg-void)' }}
        zoomControl={false}
      >
        <MapEventHandler setCurrentViewBbox={setCurrentViewBbox} />
        <ZoomControl position="topright" />

        <LayersControl position="topright">
          <LayersControl.BaseLayer checked name="Satellite (Esri)">
            <TileLayer
              attribution='&copy; <a href="https://www.esri.com/">Esri</a>'
              url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
            />
          </LayersControl.BaseLayer>

          <LayersControl.BaseLayer name="Street (OSM)">
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
          </LayersControl.BaseLayer>

          <LayersControl.BaseLayer name="Dark Map (CartoDB)">
            <TileLayer
              attribution='&copy; <a href="https://carto.com/attributions">CARTO</a>'
              url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
            />
          </LayersControl.BaseLayer>

          {geojsonData && (
            <LayersControl.Overlay checked name="Road Skeleton">
               <LayerGroup>
                 <GeoJSON 
                   key={`geojson-${geojsonData.features?.length || 0}`} 
                   data={geojsonData} 
                   style={(feature: any) => {
                     const w = feature?.properties?.weight || 0;
                     const color = w > 400 ? '#ef4444' : w > 200 ? '#f97316' : w > 100 ? '#eab308' : '#0ea5e9';
                     if (simulationResult) {
                       // When ablation is active, dim the heatmap so bypass routes pop out
                       return { color, weight: w > 200 ? 3 : 2, opacity: 0.25 };
                     }
                     if (routingMode || shortestPath) {
                       return { color, weight: w > 200 ? 3 : 2, opacity: 0.25 };
                     }
                     return { color, weight: w > 200 ? 3 : 2, opacity: 0.8 };
                   }} 
                 />
               </LayerGroup>
            </LayersControl.Overlay>
          )}

          {ablationMode && !simulationResult && gatekeeperData?.nodes?.map((node, index) => (
            <CircleMarker 
              key={node.node_id}
              center={[node.lat, node.lon]} 
              radius={12} 
              pathOptions={{ color: '#fff', weight: 3, fillColor: '#ef4444', fillOpacity: 1 }}
            >
              <Popup autoPan={false}>
                <div style={{ textAlign: 'center', padding: '4px' }}>
                  <div style={{ fontSize: '12px', fontWeight: 'bold', color: 'var(--red)', marginBottom: '4px', textTransform: 'uppercase' }}>Target Identified</div>
                  <div style={{ fontSize: '11px', color: '#333', marginBottom: '4px', fontWeight: 600 }}>Rank #{index + 1} Bottleneck</div>
                  <div style={{ fontSize: '10px', color: '#666', marginBottom: '12px' }}>ID: {node.node_id?.substring(0,8)}...</div>
                  <button 
                    onClick={(e) => {
                      e.stopPropagation();
                      setAblationNode(node);
                      simulateNodeMutation.mutate(
                        { node_id: node.node_id, scenario: 'flood' },
                        { onSuccess: (res) => { setSimulationResult(res); setAblationMode(false); } }
                      );
                    }}
                    disabled={simulateNodeMutation.isPending}
                    style={{ background: 'var(--red)', color: 'white', border: 'none', padding: '8px 16px', borderRadius: '4px', cursor: 'pointer', fontWeight: 'bold', fontSize: '11px', width: '100%' }}
                  >
                    {simulateNodeMutation.isPending ? 'Simulating...' : 'DETONATE / DESTROY'}
                  </button>
                </div>
              </Popup>
            </CircleMarker>
          ))}

          {simulationResult && ablationNode && (
            <>
              {/* Mark the destroyed node */}
              <CircleMarker 
                center={[ablationNode.lat, ablationNode.lon]} 
                radius={8} 
                pathOptions={{ color: '#000', weight: 2, fillColor: '#ef4444', fillOpacity: 1 }}
              >
                <Popup autoPan={false}>
                  <div style={{ color: 'var(--red)', fontWeight: 'bold', fontSize: '12px', textAlign: 'center' }}>
                    Destroyed Intersection
                  </div>
                </Popup>
              </CircleMarker>

              {/* Show isolated/disconnected nodes */}
              {simulationResult.disconnected_nodes?.map((nodeIdStr: string) => {
                const parts = nodeIdStr.split(',');
                if(parts.length !== 2) return null;
                const lat = parseFloat(parts[0]);
                const lon = parseFloat(parts[1]);
                return (
                  <CircleMarker 
                    key={`disc-${nodeIdStr}`}
                    center={[lat, lon]} 
                    radius={3} 
                    pathOptions={{ color: 'transparent', fillColor: '#f97316', fillOpacity: 0.8 }}
                  />
                );
              })}

              {/* Show local bypass route */}
              {simulationResult.rerouting_paths?.bypass && (
                <Polyline 
                  positions={simulationResult.rerouting_paths.bypass}
                  pathOptions={{ color: '#10b981', weight: 4, dashArray: '8, 8', opacity: 0.9 }}
                >
                  <Popup autoPan={false}>
                    <div style={{ color: '#10b981', fontWeight: 'bold', fontSize: '11px' }}>Local Bypass Route</div>
                  </Popup>
                </Polyline>
              )}
            </>
          )}

          {routingOrigin && (
            <CircleMarker center={[routingOrigin.lat, routingOrigin.lon]} radius={8} pathOptions={{ color: 'white', fillColor: 'var(--green)', fillOpacity: 1, weight: 2 }}>
              <Popup autoPan={false}><div style={{fontWeight:'bold', color:'var(--green)'}}>Origin</div></Popup>
            </CircleMarker>
          )}
          {routingDest && (
            <CircleMarker center={[routingDest.lat, routingDest.lon]} radius={8} pathOptions={{ color: 'white', fillColor: 'var(--brand-blue)', fillOpacity: 1, weight: 2 }}>
              <Popup autoPan={false}><div style={{fontWeight:'bold', color:'var(--brand-blue)'}}>Destination</div></Popup>
            </CircleMarker>
          )}
          {shortestPath && shortestPath.path_coords && (
            <LayerGroup>
              <Polyline 
                positions={shortestPath.path_coords}
                pathOptions={{ color: ablationNode ? 'var(--text-muted)' : '#ef4444', weight: ablationNode ? 2 : 4, dashArray: '5, 10' }}
              />
            </LayerGroup>
          )}
          {ablationNode && reroutedPath && reroutedPath.path_coords && (
            <LayerGroup>
              <Polyline 
                positions={reroutedPath.path_coords}
                pathOptions={{ color: '#ef4444', weight: 4, dashArray: '5, 10' }}
              />
            </LayerGroup>
          )}

          <DraggableTargetPin />

        </LayersControl>
      </MapContainer>

      {isFetching && (
        <div style={{ position: 'absolute', top: 12, left: '50%', transform: 'translateX(-50%)', background: 'var(--brand-blue)', color: 'white', padding: '6px 16px', borderRadius: '20px', fontSize: 12, fontWeight: 600, zIndex: 1000, boxShadow: '0 4px 12px rgba(0,0,0,0.3)', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div className="spinner" style={{ width: 14, height: 14, border: '2px solid white', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 1s linear infinite' }}></div>
          Extracting Roads Realtime...
        </div>
      )}

      {!isFetching && currentViewBbox !== analyzeBbox && (
        <button 
          id="tour-start-model"
          onClick={handleAnalyzeClick}
          style={{ position: 'absolute', top: 20, left: '50%', transform: 'translateX(-50%)', background: 'var(--brand-blue)', color: 'white', border: 'none', padding: '10px 24px', borderRadius: '24px', fontSize: 14, fontWeight: 'bold', cursor: 'pointer', zIndex: 1000, boxShadow: '0 4px 16px rgba(0,0,0,0.4)', textTransform: 'uppercase', letterSpacing: '0.5px' }}
        >
         Start Model
        </button>
      )}

      {routingMode && (isPathError || (ablationNode && isRerouteError)) && (
        <div style={{ position: 'absolute', top: 70, left: '50%', transform: 'translateX(-50%)', background: 'var(--red)', color: 'white', padding: '6px 16px', borderRadius: '20px', fontSize: 12, fontWeight: 600, zIndex: 1000, boxShadow: '0 4px 12px rgba(0,0,0,0.3)' }}>
          {isRerouteError ? "No Rerouted Path Found! Target isolated." : "No Path Found! Nodes are in disconnected networks."}
        </div>
      )}

      <div style={{ position: 'absolute', bottom: 12, left: 12, background: 'var(--bg-card)', border: '1px solid var(--border-card)', borderRadius: 8, padding: '8px 12px', boxShadow: 'var(--shadow-md)', zIndex: 1000, pointerEvents: 'auto' }}>
        <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 6, textTransform: 'uppercase', letterSpacing: '0.08em', fontWeight: 600 }}>Street Importance</div>
        {[
          { color: '#ef4444', label: 'Critical Bottleneck' },
          { color: '#f97316', label: 'Important' },
          { color: '#eab308', label: 'Moderate' },
          { color: '#0ea5e9', label: 'Safe' },
        ].map((item) => (
          <div key={item.label} style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4, fontSize: 10, color: 'var(--text-secondary)' }}>
            <div style={{ width: 12, height: 12, borderRadius: '50%', background: item.color, boxShadow: `0 0 4px ${item.color}` }} />
            {item.label}
          </div>
        ))}
      </div>
    </div>
  );
}
