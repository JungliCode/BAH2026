// frontend/src/components/map/MapView.tsx
// =========================================
// Interactive Leaflet map — road network, criticality heatmap, simulation overlay.
// React-leaflet wrapper with dynamic layer toggling.

import React, { useEffect, useRef } from 'react'
import { MapContainer, TileLayer, GeoJSON, CircleMarker, Popup, useMap } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { useAppStore } from '@/store/appStore'
import { useGraphGeoJSON, useCriticalityMap } from '@/api/client'

// Bengaluru center
const BENGALURU_CENTER: [number, number] = [12.9716, 77.5946]
const DEFAULT_ZOOM = 11

interface MapViewProps {
  onNodeClick?: (nodeId: string) => void
  style?: React.CSSProperties
}

export default function MapView({ onNodeClick, style }: MapViewProps) {
  const showRoadNetwork = useAppStore((s) => s.showRoadNetwork)
  const showCriticalNodes = useAppStore((s) => s.showCriticalNodes)
  const criticalNodes = useAppStore((s) => s.criticalNodes)
  const selectedNode = useAppStore((s) => s.selectedNode)
  const simulationResult = useAppStore((s) => s.simulationResult)

  const { data: geojsonData } = useGraphGeoJSON()

  // Criticality colour scale: green → yellow → red based on rank
  const getCriticalityColor = (rank: number, total: number): string => {
    const t = rank / total
    if (t < 0.2) return '#ef4444'       // top 20% — critical (red)
    if (t < 0.5) return '#f59e0b'       // top 50% — moderate (amber)
    return '#22c55e'                     // rest — normal (green)
  }

  return (
    <div
      className="map-container"
      style={{ height: '100%', minHeight: 400, ...style }}
    >
      <MapContainer
        center={BENGALURU_CENTER}
        zoom={DEFAULT_ZOOM}
        style={{ height: '100%', width: '100%' }}
        zoomControl={false}
      >
        {/* Dark base map tile */}
        <TileLayer
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
          maxZoom={19}
        />

        {/* Road network GeoJSON layer */}
        {showRoadNetwork && geojsonData && (
          <GeoJSON
            data={geojsonData}
            style={(feature) => ({
              color: feature?.properties?.flood_risk_score > 0.3 ? '#f59e0b' : '#00d4ff',
              weight: 1.5,
              opacity: 0.7,
            })}
          />
        )}

        {/* Critical node markers */}
        {showCriticalNodes && criticalNodes.map((node, i) => (
          <CircleMarker
            key={node.node_id}
            center={[node.lat, node.lon]}
            radius={i < 5 ? 10 : i < 20 ? 7 : 5}
            pathOptions={{
              fillColor: getCriticalityColor(node.rank, criticalNodes.length),
              fillOpacity: 0.85,
              color: '#fff',
              weight: selectedNode === node.node_id ? 3 : 1,
            }}
            eventHandlers={{
              click: () => {
                if (onNodeClick) onNodeClick(node.node_id)
              },
            }}
          >
            <Popup>
              <div style={{ fontFamily: 'Inter, sans-serif', minWidth: 180 }}>
                <div style={{ fontWeight: 600, marginBottom: 4 }}>Junction #{node.rank}</div>
                <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                  <div>Betweenness: {node.betweenness.toFixed(4)}</div>
                  <div>Flood Risk: {(node.flood_risk_score * 100).toFixed(1)}%</div>
                  <div>Criticality: {node.criticality_score.toFixed(4)}</div>
                  <div style={{ marginTop: 6, fontSize: '0.7rem' }}>
                    {node.lat.toFixed(5)}, {node.lon.toFixed(5)}
                  </div>
                </div>
                <button
                  onClick={() => onNodeClick?.(node.node_id)}
                  style={{
                    marginTop: 8,
                    background: '#ef4444',
                    color: '#fff',
                    border: 'none',
                    borderRadius: 4,
                    padding: '4px 10px',
                    fontSize: '0.75rem',
                    cursor: 'pointer',
                    width: '100%',
                  }}
                >
                  Simulate Removal
                </button>
              </div>
            </Popup>
          </CircleMarker>
        ))}

        {/* Highlight disconnected nodes after simulation */}
        {simulationResult?.disconnected_nodes.map((nodeId) => {
          const parts = nodeId.split(',')
          if (parts.length !== 2) return null
          const lat = parseFloat(parts[0])
          const lon = parseFloat(parts[1])
          if (isNaN(lat) || isNaN(lon)) return null
          return (
            <CircleMarker
              key={`disc-${nodeId}`}
              center={[lat, lon]}
              radius={4}
              pathOptions={{ fillColor: '#ef4444', fillOpacity: 0.6, color: 'transparent' }}
            />
          )
        })}

        <MapControls />
      </MapContainer>
    </div>
  )
}

// ── Layer Control Overlay ─────────────────────────────────────────────────────
function MapControls() {
  const map = useMap()
  const { showRoadNetwork, toggleRoadNetwork, showCriticalNodes, toggleCriticalNodes } =
    useAppStore()

  return (
    <div
      style={{
        position: 'absolute',
        top: 12,
        right: 12,
        zIndex: 1000,
        background: 'rgba(10,22,40,0.85)',
        border: '1px solid rgba(0,212,255,0.2)',
        borderRadius: 8,
        padding: '10px 14px',
        display: 'flex',
        flexDirection: 'column',
        gap: 8,
        backdropFilter: 'blur(8px)',
      }}
    >
      <LayerToggle label="Road Network" active={showRoadNetwork} onToggle={toggleRoadNetwork} color="#00d4ff" />
      <LayerToggle label="Critical Nodes" active={showCriticalNodes} onToggle={toggleCriticalNodes} color="#ef4444" />
    </div>
  )
}

function LayerToggle({ label, active, onToggle, color }: {
  label: string; active: boolean; onToggle: () => void; color: string
}) {
  return (
    <button
      onClick={onToggle}
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 8,
        background: 'transparent',
        border: 'none',
        color: active ? '#e2e8f0' : '#475569',
        cursor: 'pointer',
        fontSize: '0.75rem',
        fontFamily: 'Inter, sans-serif',
        padding: 0,
      }}
    >
      <div style={{
        width: 12, height: 12, borderRadius: 3,
        background: active ? color : 'transparent',
        border: `1.5px solid ${color}`,
        flexShrink: 0,
      }} />
      {label}
    </button>
  )
}
