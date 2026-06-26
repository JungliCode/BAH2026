// components/panels/MapArea.tsx
// ==================================
// Center pane: Renders the SVG map or Leaflet map.
// Based exactly on the provided mockup.

import React from 'react'
import './MapArea.css'

export default function MapArea() {
  return (
    <div className="map-area" aria-label="Interactive road map">
      <div className="map-canvas">
        <div className="map-bg" aria-hidden="true" />
        
        <div className="map-city-label">
          <div className="city-name">BENGALURU</div>
        </div>

        {/* Simulated road network SVG from mockup */}
        <svg className="map-svg" viewBox="0 0 600 440" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
          {/* Major roads - blue */}
          <line x1="80" y1="80" x2="520" y2="360" stroke="#1d4ed8" strokeOpacity="0.4" strokeWidth="2" />
          <line x1="300" y1="30" x2="300" y2="420" stroke="#1d4ed8" strokeOpacity="0.4" strokeWidth="2" />
          <line x1="30" y1="220" x2="570" y2="220" stroke="#1d4ed8" strokeOpacity="0.4" strokeWidth="2" />
          <line x1="150" y1="30" x2="450" y2="420" stroke="#1d4ed8" strokeOpacity="0.3" strokeWidth="1.5" />
          <line x1="450" y1="30" x2="150" y2="420" stroke="#1d4ed8" strokeOpacity="0.3" strokeWidth="1.5" />
          
          {/* Secondary roads */}
          <line x1="100" y1="120" x2="500" y2="120" stroke="#1e3a5f" strokeWidth="1" />
          <line x1="100" y1="320" x2="500" y2="320" stroke="#1e3a5f" strokeWidth="1" />
          <line x1="150" y1="60" x2="150" y2="380" stroke="#1e3a5f" strokeWidth="1" />
          <line x1="450" y1="60" x2="450" y2="380" stroke="#1e3a5f" strokeWidth="1" />
          <line x1="200" y1="60" x2="200" y2="380" stroke="#1e3a5f" strokeOpacity="0.8" strokeWidth="0.8" />
          <line x1="400" y1="60" x2="400" y2="380" stroke="#1e3a5f" strokeOpacity="0.8" strokeWidth="0.8" />
          <line x1="100" y1="170" x2="500" y2="170" stroke="#1e3a5f" strokeOpacity="0.8" strokeWidth="0.8" />
          <line x1="100" y1="270" x2="500" y2="270" stroke="#1e3a5f" strokeOpacity="0.8" strokeWidth="0.8" />

          {/* Critical roads - highlighted */}
          <line x1="250" y1="200" x2="350" y2="240" stroke="#ef4444" strokeWidth="3" opacity="0.8" />
          <line x1="150" y1="120" x2="300" y2="220" stroke="#ef4444" strokeWidth="2.5" opacity="0.7" />
          <line x1="300" y1="150" x2="450" y2="170" stroke="#f97316" strokeWidth="2.5" opacity="0.7" />
          <line x1="200" y1="270" x2="350" y2="320" stroke="#f97316" strokeWidth="2" opacity="0.6" />
          <line x1="350" y1="120" x2="450" y2="220" stroke="#eab308" strokeWidth="2" opacity="0.6" />

          {/* Gatekeeper nodes */}
          <circle cx="300" cy="220" r="10" fill="#ef4444" fillOpacity="0.25" stroke="#ef4444" strokeWidth="1.5" />
          <circle cx="300" cy="220" r="5" fill="#ef4444" />
          
          <circle cx="150" cy="220" r="8" fill="#f97316" fillOpacity="0.25" stroke="#f97316" strokeWidth="1.5" />
          <circle cx="150" cy="220" r="4" fill="#f97316" />
          
          <circle cx="450" cy="170" r="8" fill="#f97316" fillOpacity="0.25" stroke="#f97316" strokeWidth="1.5" />
          <circle cx="450" cy="170" r="4" fill="#f97316" />
          
          <circle cx="300" cy="120" r="7" fill="#eab308" fillOpacity="0.25" stroke="#eab308" strokeWidth="1.5" />
          <circle cx="300" cy="120" r="3.5" fill="#eab308" />
          
          <circle cx="200" cy="320" r="6" fill="#eab308" fillOpacity="0.25" stroke="#eab308" strokeWidth="1" />
          <circle cx="200" cy="320" r="3" fill="#eab308" />

          {/* Node labels */}
          <text x="312" y="216" fill="#fca5a5" fontSize="9" fontFamily="Inter,sans-serif">Silk Board</text>
          <text x="162" y="216" fill="#fdba74" fontSize="9" fontFamily="Inter,sans-serif">KR Puram</text>
          <text x="458" y="166" fill="#fdba74" fontSize="9" fontFamily="Inter,sans-serif">Hebbal</text>
          <text x="308" y="116" fill="#fde68a" fontSize="9" fontFamily="Inter,sans-serif">Bellary Rd</text>

          {/* Betweenness heatmap blobs */}
          <ellipse cx="300" cy="220" rx="60" ry="40" fill="#ef4444" fillOpacity="0.06" />
          <ellipse cx="150" cy="180" rx="50" ry="35" fill="#f97316" fillOpacity="0.03" />
          <ellipse cx="420" cy="200" rx="45" ry="30" fill="#f97316" fillOpacity="0.03" />
        </svg>

        {/* Controls */}
        <div className="map-controls">
          <button className="map-btn" aria-label="Zoom in">+</button>
          <button className="map-btn" aria-label="Zoom out">−</button>
          <button className="map-btn" aria-label="Reset view">⌂</button>
          <button className="map-btn" aria-label="Layers">⌘</button>
          <button className="map-btn" aria-label="Fullscreen">⛶</button>
        </div>

        {/* Compass */}
        <div className="map-compass" aria-hidden="true">N</div>

        {/* Legend */}
        <div className="map-legend">
          <div className="legend-title">Criticality</div>
          <div className="legend-row">
            <div className="legend-line" style={{ background: '#ef4444' }} /> Critical (BC &gt; 0.8)
          </div>
          <div className="legend-row">
            <div className="legend-line" style={{ background: '#f97316' }} /> High (BC 0.6–0.8)
          </div>
          <div className="legend-row">
            <div className="legend-line" style={{ background: '#eab308' }} /> Medium (BC 0.4–0.6)
          </div>
          <div className="legend-row">
            <div className="legend-line" style={{ background: '#3b82f6' }} /> Road network
          </div>
        </div>

        {/* Scale */}
        <div className="map-scale" aria-hidden="true">
          5 km &nbsp;|&nbsp; 1:50,000
        </div>
      </div>
    </div>
  )
}
