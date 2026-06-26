// tabs/map/MapCanvas.tsx
// Interactive SVG/Leaflet map showing critical node overlays

import React from 'react'
import { useAppStore } from '@/store/appStore'
import '@/components/shared/shared.css'

// Critical node positions (lat/lon expressed as SVG coords for static demo)
const NODES = [
  { cx: 300, cy: 220, r: 10, fill: '#ef4444', label: 'Silk Board', lx: 312, ly: 216, lc: '#fca5a5' },
  { cx: 150, cy: 220, r: 8,  fill: '#f97316', label: 'KR Puram',   lx: 162, ly: 216, lc: '#fdba74' },
  { cx: 450, cy: 170, r: 8,  fill: '#f97316', label: 'Hebbal',      lx: 458, ly: 166, lc: '#fdba74' },
  { cx: 300, cy: 120, r: 7,  fill: '#eab308', label: 'Bellary Rd',  lx: 308, ly: 116, lc: '#fde68a' },
  { cx: 200, cy: 320, r: 6,  fill: '#eab308', label: 'Maratha.',    lx: 212, ly: 316, lc: '#fde68a' },
]

export default function MapCanvas() {
  const layers = useAppStore((s) => s.layers)
  const selectedNode = useAppStore((s) => s.selectedNode)
  const setSelectedNode = useAppStore((s) => s.setSelectedNode)

  return (
    <div style={{ flex: 1, background: '#0d1117', position: 'relative', overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>

      {/* Grid background */}
      <div style={{
        position: 'absolute', inset: 0,
        backgroundImage: 'repeating-linear-gradient(0deg,transparent,transparent 39px,#131c2e 39px,#131c2e 40px),repeating-linear-gradient(90deg,transparent,transparent 39px,#131c2e 39px,#131c2e 40px)',
        opacity: 0.5, pointerEvents: 'none',
      }} />

      {/* City label */}
      <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%,-50%)', pointerEvents: 'none', zIndex: 1 }}>
        <div style={{ fontSize: 16, color: 'rgba(126,200,240,0.15)', letterSpacing: '0.25em', fontWeight: 700, textTransform: 'uppercase' }}>BENGALURU</div>
      </div>

      {/* Road network SVG */}
      <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', zIndex: 2 }} viewBox="0 0 600 440" preserveAspectRatio="xMidYMid slice">
        
        {/* Road network layer */}
        {layers.roadNetwork && <>
          <line x1="80"  y1="80"  x2="520" y2="360" stroke="#1d4ed8" strokeOpacity="0.4" strokeWidth="2"/>
          <line x1="300" y1="30"  x2="300" y2="420" stroke="#1d4ed8" strokeOpacity="0.4" strokeWidth="2"/>
          <line x1="30"  y1="220" x2="570" y2="220" stroke="#1d4ed8" strokeOpacity="0.4" strokeWidth="2"/>
          <line x1="150" y1="30"  x2="450" y2="420" stroke="#1d4ed8" strokeOpacity="0.3" strokeWidth="1.5"/>
          <line x1="450" y1="30"  x2="150" y2="420" stroke="#1d4ed8" strokeOpacity="0.3" strokeWidth="1.5"/>
          <line x1="100" y1="120" x2="500" y2="120" stroke="#1e3a5f" strokeWidth="1"/>
          <line x1="100" y1="320" x2="500" y2="320" stroke="#1e3a5f" strokeWidth="1"/>
          <line x1="150" y1="60"  x2="150" y2="380" stroke="#1e3a5f" strokeWidth="1"/>
          <line x1="450" y1="60"  x2="450" y2="380" stroke="#1e3a5f" strokeWidth="1"/>
          <line x1="200" y1="60"  x2="200" y2="380" stroke="#1e3a5f" strokeOpacity="0.8" strokeWidth="0.8"/>
          <line x1="400" y1="60"  x2="400" y2="380" stroke="#1e3a5f" strokeOpacity="0.8" strokeWidth="0.8"/>
          <line x1="100" y1="170" x2="500" y2="170" stroke="#1e3a5f" strokeOpacity="0.8" strokeWidth="0.8"/>
          <line x1="100" y1="270" x2="500" y2="270" stroke="#1e3a5f" strokeOpacity="0.8" strokeWidth="0.8"/>
        </>}

        {/* Critical roads */}
        {layers.criticalRoads && <>
          <line x1="250" y1="200" x2="350" y2="240" stroke="#ef4444" strokeWidth="3" opacity="0.85"/>
          <line x1="150" y1="120" x2="300" y2="220" stroke="#ef4444" strokeWidth="2.5" opacity="0.75"/>
          <line x1="300" y1="150" x2="450" y2="170" stroke="#f97316" strokeWidth="2.5" opacity="0.7"/>
          <line x1="200" y1="270" x2="350" y2="320" stroke="#f97316" strokeWidth="2" opacity="0.65"/>
          <line x1="350" y1="120" x2="450" y2="220" stroke="#eab308" strokeWidth="2" opacity="0.6"/>
        </>}

        {/* Flood zones */}
        {layers.floodZones && <>
          <ellipse cx="300" cy="340" rx="90" ry="40" fill="#22c55e" fillOpacity="0.07"/>
          <ellipse cx="150" cy="280" rx="70" ry="35" fill="#22c55e" fillOpacity="0.05"/>
        </>}

        {/* Betweenness heatmap blobs */}
        {layers.highRiskNodes && <>
          <ellipse cx="300" cy="220" rx="60" ry="40" fill="#ef4444" fillOpacity="0.06"/>
          <ellipse cx="150" cy="180" rx="50" ry="35" fill="#f97316" fillOpacity="0.04"/>
          <ellipse cx="420" cy="200" rx="45" ry="30" fill="#f97316" fillOpacity="0.04"/>
        </>}

        {/* Gatekeeper nodes */}
        {layers.highRiskNodes && NODES.map((n) => (
          <g key={n.label} style={{ cursor: 'pointer' }} onClick={() => setSelectedNode(n.label)}>
            <circle cx={n.cx} cy={n.cy} r={n.r + 4} fill={n.fill} fillOpacity="0.15" stroke={n.fill} strokeWidth={selectedNode === n.label ? 2.5 : 1.5}/>
            <circle cx={n.cx} cy={n.cy} r={n.r / 2} fill={n.fill}/>
            <text x={n.lx} y={n.ly} fill={n.lc} fontSize="9" fontFamily="Inter,sans-serif">{n.label}</text>
          </g>
        ))}
      </svg>

      {/* Map controls */}
      <div style={{ position: 'absolute', top: 12, right: 12, display: 'flex', flexDirection: 'column', gap: 4, zIndex: 20 }}>
        {['+', '−', '⌂', '⌘', '⛶'].map((icon) => (
          <button key={icon} className="map-btn" aria-label={icon}>{icon}</button>
        ))}
      </div>

      {/* Compass */}
      <div style={{ position: 'absolute', top: 12, left: 12, background: 'rgba(12,18,32,0.85)', border: '1px solid #1e2d4a', borderRadius: '50%', width: 36, height: 36, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 10, color: '#4a6080', fontWeight: 600, backdropFilter: 'blur(4px)', zIndex: 20 }}>
        N
      </div>

      {/* Legend */}
      <div style={{ position: 'absolute', bottom: 12, left: 12, background: 'rgba(12,18,32,0.88)', border: '1px solid #1e2d4a', borderRadius: 8, padding: '8px 12px', backdropFilter: 'blur(4px)', zIndex: 20 }}>
        <div style={{ fontSize: 10, color: '#4a6080', marginBottom: 6, textTransform: 'uppercase', letterSpacing: '0.08em', fontWeight: 600 }}>Criticality</div>
        {[
          { color: '#ef4444', label: 'Critical (BC > 0.8)' },
          { color: '#f97316', label: 'High (BC 0.6–0.8)' },
          { color: '#eab308', label: 'Medium (BC 0.4–0.6)' },
          { color: '#3b82f6', label: 'Road network' },
        ].map((item) => (
          <div key={item.label} style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4, fontSize: 10, color: '#64748b' }}>
            <div style={{ width: 20, height: 2, borderRadius: 1, background: item.color }} />
            {item.label}
          </div>
        ))}
      </div>

      {/* Scale */}
      <div style={{ position: 'absolute', bottom: 12, right: 12, background: 'rgba(12,18,32,0.85)', border: '1px solid #1e2d4a', borderRadius: 4, padding: '4px 8px', fontSize: 10, color: '#4a6080', fontFamily: 'JetBrains Mono, monospace', zIndex: 20 }}>
        5 km &nbsp;|&nbsp; 1:50,000
      </div>
    </div>
  )
}
