import React, { useState } from 'react';
import { MapContainer, TileLayer, Polyline, CircleMarker } from 'react-leaflet';
import { Maximize2, ZoomIn, ZoomOut, Crosshair } from 'lucide-react';
import 'leaflet/dist/leaflet.css';
import './RoadExtractionTab.css';

// Real coordinates of road segments in Bengaluru for vector simulation
const SKELETON_ROADS = [
  [[13.0358, 77.5978], [12.9766, 77.5726], [12.9176, 77.6244]], // North-South
  [[12.9404, 77.5293], [12.9766, 77.5726], [12.9784, 77.6408], [12.9562, 77.7011]], // East-West
  [[12.9896, 77.6976], [12.9562, 77.7011], [12.9176, 77.6244]], // ORR East
];

// Disjoint gaps to be healed
const GAP_1 = [[12.9766, 77.5726], [12.9896, 77.6976]]; // Majestic to KR Puram Gap
const GAP_2 = [[12.9176, 77.6244], [12.9562, 77.7011]]; // Silk Board to Marathahalli Gap

export default function RoadExtractionTab() {
  const [zoom, setZoom] = useState<number>(12);
  const [subView, setSubView] = useState<'segmentation' | 'healing'>('segmentation');
  
  // Phase II States
  const [erodeIterations, setErodeIterations] = useState<number>(3);
  const [gapDistance, setGapDistance] = useState<number>(50);
  const [angleTolerance, setAngleTolerance] = useState<number>(45);

  // Dynamic calculations for healing feedback
  const healedGapsCount = Math.round(gapDistance * 0.24 + angleTolerance * 0.12);
  const skeletonNodes = 127 - (erodeIterations * 8);
  const skeletonEdges = 184 - (erodeIterations * 12);

  return (
    <div className="road-extraction-tab">
      {/* Top Info Bar */}
      <div className="extraction-header">
        <div className="header-info">
          <h1>Road Extraction & Topological Healing</h1>
          <p>Phase I & II: AI Road Segmentation and Morphological Centerline Reconstruction</p>
        </div>
        
        {/* Sub-navigation Toggles */}
        <div className="sub-view-toggle">
          <button 
            className={`toggle-btn ${subView === 'segmentation' ? 'active' : ''}`}
            onClick={() => setSubView('segmentation')}
          >
            1. AI Segmentation (Phase I)
          </button>
          <button 
            className={`toggle-btn ${subView === 'healing' ? 'active' : ''}`}
            onClick={() => setSubView('healing')}
          >
            2. Skeletonization & Healing (Phase II)
          </button>
        </div>
      </div>

      {subView === 'segmentation' ? (
        /* ── Phase I: AI Segmentation View ── */
        <div className="extraction-panels">
          {/* Left Panel: Input */}
          <div className="extraction-card">
            <div className="card-header">
              <div className="card-title">
                <span className="dot blue"></span>
                INPUT: SENTINEL-2 SATELLITE IMAGERY
              </div>
              <div className="card-actions">
                <button title="Toggle Crosshair"><Crosshair size={14} /></button>
                <button title="Maximize"><Maximize2 size={14} /></button>
              </div>
            </div>
            
            <div className="viewport-container">
              <MapContainer 
                center={[12.9716, 77.5946]} 
                zoom={zoom} 
                style={{ width: '100%', height: '100%', background: '#090d16' }}
                zoomControl={false}
              >
                <TileLayer
                  attribution='Tiles &copy; Esri &mdash; Source: Esri'
                  url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
                />
              </MapContainer>

              <div className="hud-coordinates">
                <div className="hud-row"><span>CENTER LAT</span><strong>12.9716° N</strong></div>
                <div className="hud-row"><span>CENTER LON</span><strong>77.5946° E</strong></div>
                <div className="hud-row"><span>BAND FOCUS</span><strong>R, G, B, NIR</strong></div>
              </div>
            </div>
          </div>

          {/* Right Panel: Output */}
          <div className="extraction-card">
            <div className="card-header">
              <div className="card-title">
                <span className="dot green"></span>
                OUTPUT: AI SEGFORMER ROAD MASK
              </div>
              <div className="card-actions">
                <button title="Toggle Crosshair"><Crosshair size={14} /></button>
                <button title="Maximize"><Maximize2 size={14} /></button>
              </div>
            </div>

            <div className="viewport-container">
              <MapContainer 
                center={[12.9716, 77.5946]} 
                zoom={zoom} 
                style={{ width: '100%', height: '100%', background: '#020617' }}
                zoomControl={false}
              >
                {/* Dark Base Map for road mask contrast */}
                <TileLayer
                  attribution='&copy; CARTO'
                  url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{y}/{x}{r}.png"
                />
                {/* Extracted Road Mask Overlay */}
                {SKELETON_ROADS.map((road, idx) => (
                  <Polyline key={idx} positions={road as any} color="var(--green)" weight={4} opacity={0.9} />
                ))}
              </MapContainer>

              <div className="hud-coordinates">
                <div className="hud-row"><span>CENTER LAT</span><strong>12.9716° N</strong></div>
                <div className="hud-row"><span>CENTER LON</span><strong>77.5946° E</strong></div>
                <div className="hud-row"><span>ROAD PIXELS</span><strong className="text-green">8,231 km</strong></div>
              </div>
            </div>
          </div>
        </div>
      ) : (
        /* ── Phase II: Skeletonization & MST Healing View ── */
        <div className="extraction-panels">
          
          {/* Left Panel: Thinning */}
          <div className="extraction-card">
            <div className="card-header">
              <div className="card-title">
                <span className="dot green"></span>
                1. CENTERLINE THINNING & SKELETONIZATION
              </div>
            </div>
            
            <div className="viewport-container">
              <MapContainer 
                center={[12.9716, 77.5946]} 
                zoom={zoom} 
                style={{ width: '100%', height: '100%', background: '#020617' }}
                zoomControl={false}
              >
                <TileLayer
                  attribution='&copy; CARTO'
                  url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{y}/{x}{r}.png"
                />
                {/* Thinning Line Width decreases based on iterations */}
                {SKELETON_ROADS.map((road, idx) => (
                  <Polyline 
                    key={idx} 
                    positions={road as any} 
                    color="var(--green-dim)" 
                    weight={Math.max(1, 6 - erodeIterations)} 
                    opacity={0.8} 
                  />
                ))}
                
                {/* Nodes at intersections */}
                <CircleMarker center={[12.9766, 77.5726]} radius={4} fillColor="var(--brand-blue-dim)" color="#fff" weight={1} fillOpacity={0.9} />
                <CircleMarker center={[12.9176, 77.6244]} radius={4} fillColor="var(--brand-blue-dim)" color="#fff" weight={1} fillOpacity={0.9} />
                <CircleMarker center={[12.9896, 77.6976]} radius={4} fillColor="var(--brand-blue-dim)" color="#fff" weight={1} fillOpacity={0.9} />
              </MapContainer>

              {/* Controls & HUD */}
              <div className="skeleton-controls-hud">
                <div className="skeleton-slider">
                  <label>Thinning Iterations: <strong>{erodeIterations}</strong></label>
                  <input 
                    type="range" 
                    min="1" 
                    max="5" 
                    value={erodeIterations}
                    onChange={(e) => setErodeIterations(parseInt(e.target.value))}
                  />
                </div>
                <div className="hud-coordinates inline-hud">
                  <div className="hud-row"><span>NODES GATED</span><strong>{skeletonNodes}</strong></div>
                  <div className="hud-row"><span>EDGES GATED</span><strong>{skeletonEdges}</strong></div>
                </div>
              </div>
            </div>
          </div>

          {/* Right Panel: Topological Healing */}
          <div className="extraction-card">
            <div className="card-header">
              <div className="card-title">
                <span className="dot yellow"></span>
                2. TOPOLOGICAL MST GAP HEALING
              </div>
            </div>

            <div className="viewport-container">
              <MapContainer 
                center={[12.9716, 77.5946]} 
                zoom={zoom} 
                style={{ width: '100%', height: '100%', background: '#020617' }}
                zoomControl={false}
              >
                <TileLayer
                  attribution='&copy; CARTO'
                  url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{y}/{x}{r}.png"
                />
                
                {/* Extracted Road Segments */}
                {SKELETON_ROADS.map((road, idx) => (
                  <Polyline key={idx} positions={road as any} color="var(--green-dim)" weight={2} opacity={0.6} />
                ))}

                {/* Disjoint Gaps (Red Dashed Lines) */}
                <Polyline positions={GAP_1 as any} color="var(--red)" weight={2} dashArray="5, 5" opacity={0.8} />
                <Polyline positions={GAP_2 as any} color="var(--red)" weight={2} dashArray="5, 5" opacity={0.8} />

                {/* Healed Bridges (Yellow Lines appear based on sliders) */}
                {gapDistance >= 60 && (
                  <Polyline positions={GAP_1 as any} color="#f59e0b" weight={3.5} opacity={0.9} />
                )}
                {gapDistance >= 100 && (
                  <Polyline positions={GAP_2 as any} color="#f59e0b" weight={3.5} opacity={0.9} />
                )}
              </MapContainer>

              {/* Sliders & HUD */}
              <div className="healing-controls-hud">
                <div className="healing-sliders">
                  <div className="slider-item">
                    <label>Gap Distance Limit: <strong>{gapDistance}m</strong></label>
                    <input 
                      type="range" 
                      min="10" 
                      max="150" 
                      value={gapDistance}
                      onChange={(e) => setGapDistance(parseInt(e.target.value))}
                    />
                  </div>
                  <div className="slider-item">
                    <label>Angle Tolerance: <strong>{angleTolerance}°</strong></label>
                    <input 
                      type="range" 
                      min="15" 
                      max="90" 
                      value={angleTolerance}
                      onChange={(e) => setAngleTolerance(parseInt(e.target.value))}
                    />
                  </div>
                </div>
                <div className="hud-coordinates inline-hud">
                  <div className="hud-row"><span>GAPS HEALED</span><strong className="text-green">{healedGapsCount}</strong></div>
                  <div className="hud-row"><span>DISJOINT SETS</span><strong>{Math.max(1, 10 - healedGapsCount)}</strong></div>
                </div>
              </div>
            </div>
          </div>

        </div>
      )}

      {/* Map Control Tools Float */}
      <div className="viewport-controls">
        <button onClick={() => setZoom(z => Math.min(z + 1, 18))} title="Zoom In"><ZoomIn size={18} /></button>
        <button onClick={() => setZoom(z => Math.max(z - 1, 10))} title="Zoom Out"><ZoomOut size={18} /></button>
      </div>
    </div>
  );
}
