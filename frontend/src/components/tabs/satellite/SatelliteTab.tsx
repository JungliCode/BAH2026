// tabs/satellite/SatelliteTab.tsx — Satellite image viewer + SegFormer overlay

import React, { useState } from 'react'
import { MetricCard, Toggle, SectionLabel, SimRow } from '@/components/shared'
import '@/components/shared/shared.css'

const SOURCES = [
  { id: 'cartosat', label: 'Cartosat-3', res: '0.25m', date: '2026-01-15' },
  { id: 'sentinel', label: 'Sentinel-2', res: '10m',   date: '2026-02-08' },
  { id: 'liss4',    label: 'LISS-IV',    res: '5.8m',  date: '2026-01-28' },
]

const BANDS = ['True Colour', 'NDWI (Water)', 'NDVI (Veg)', 'False Colour']

export default function SatelliteTab() {
  const [source, setSource] = useState('cartosat')
  const [band, setBand] = useState('True Colour')
  const [showPrediction, setShowPrediction] = useState(true)
  const [showConfidence, setShowConfidence] = useState(false)
  const [opacity, setOpacity] = useState(70)
  const [monsoon, setMonsoon] = useState<'pre' | 'post'>('post')

  const currentSource = SOURCES.find((s) => s.id === source)!

  return (
    <div style={{ display: 'flex', flex: 1, overflow: 'hidden', minHeight: 0 }}>

      {/* ── Left: Source selector + options ── */}
      <aside style={{ background: '#0c1220', borderRight: '1px solid #1e2d4a', width: 260, flexShrink: 0, overflow: 'auto', padding: '12px 14px' }} className="panel-scroll">

        <SectionLabel text="Data source" />
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginBottom: 16 }}>
          {SOURCES.map((s) => (
            <button key={s.id}
              onClick={() => setSource(s.id)}
              style={{
                background: source === s.id ? 'rgba(30,58,95,0.45)' : '#111827',
                border: `1px solid ${source === s.id ? '#3b82f6' : '#1e2d4a'}`,
                borderRadius: 8, padding: '8px 10px', cursor: 'pointer',
                textAlign: 'left', transition: 'all 0.12s', color: 'inherit', fontFamily: 'inherit',
              }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: 12, fontWeight: 500, color: source === s.id ? '#60a5fa' : '#cbd5e1' }}>{s.label}</span>
                <span style={{ fontSize: 10, color: '#4a6080', fontFamily: 'monospace' }}>{s.res}</span>
              </div>
              <div style={{ fontSize: 10, color: '#3d5470', marginTop: 2 }}>Captured: {s.date}</div>
            </button>
          ))}
        </div>

        <SectionLabel text="Band combination" />
        <div className="filter-row" style={{ marginBottom: 16 }}>
          {BANDS.map((b) => (
            <button key={b} className={`filter-chip ${band === b ? 'active' : ''}`} onClick={() => setBand(b)}>{b}</button>
          ))}
        </div>

        <SectionLabel text="Overlay options" />
        <div className="panel-section" style={{ background: '#111827', borderRadius: 8, padding: '10px 12px', border: '1px solid #1e2d4a', marginBottom: 12 }}>
          <div className="layer-row">
            <span style={{ fontSize: 12, color: '#94a3b8' }}>SegFormer prediction</span>
            <Toggle on={showPrediction} onChange={() => setShowPrediction(!showPrediction)} />
          </div>
          <div className="layer-row">
            <span style={{ fontSize: 12, color: '#94a3b8' }}>Confidence heatmap</span>
            <Toggle on={showConfidence} onChange={() => setShowConfidence(!showConfidence)} />
          </div>
          <div style={{ marginTop: 10 }}>
            <div style={{ fontSize: 10, color: '#4a6080', marginBottom: 4 }}>Overlay opacity: {opacity}%</div>
            <input type="range" min={10} max={100} value={opacity} onChange={(e) => setOpacity(Number(e.target.value))}
              style={{ width: '100%', accentColor: '#3b82f6' }} />
          </div>
        </div>

        <SectionLabel text="Monsoon season" />
        <div style={{ display: 'flex', gap: 6, marginBottom: 16 }}>
          {(['pre', 'post'] as const).map((m) => (
            <button key={m} className={`filter-chip ${monsoon === m ? 'active' : ''}`}
              style={{ flex: 1, textAlign: 'center' }} onClick={() => setMonsoon(m)}>
              {m === 'pre' ? 'Pre-monsoon' : 'Post-monsoon'}
            </button>
          ))}
        </div>

        <SectionLabel text="Model info" />
        <div className="sim-panel">
          <SimRow label="Architecture" value="SegFormer-B2" />
          <SimRow label="Pretrain" value="DeepGlobe" />
          <SimRow label="Fine-tune" value="India sat." />
          <SimRow label="Input" value="512×512 px" />
          <SimRow label="Bands used" value="R, G, B, NIR" />
        </div>
      </aside>

      {/* ── Center: Image viewer ── */}
      <main style={{ flex: 1, background: '#0d1117', position: 'relative', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        
        {/* Image header */}
        <div style={{ padding: '10px 16px', background: '#0c1220', borderBottom: '1px solid #1e2d4a', display: 'flex', alignItems: 'center', gap: 16, flexShrink: 0 }}>
          <span style={{ fontSize: 11, color: '#60a5fa', fontWeight: 500 }}>{currentSource.label}</span>
          <span style={{ fontSize: 11, color: '#4a6080' }}>{band}</span>
          <span style={{ fontSize: 11, color: '#4a6080' }}>Bengaluru, Karnataka</span>
          <span style={{ fontSize: 11, color: '#4a6080', fontFamily: 'monospace' }}>12.97°N 77.59°E</span>
          <span style={{ fontSize: 10, color: '#3d5470', marginLeft: 'auto' }}>Resolution: {currentSource.res}</span>
          <span style={{ fontSize: 10, color: '#3d5470' }}>Date: {currentSource.date}</span>
        </div>

        {/* Simulated satellite + prediction overlay */}
        <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
          {/* Grid simulating satellite image */}
          <div style={{
            position: 'absolute', inset: 0,
            background: `repeating-linear-gradient(0deg, transparent, transparent 29px, #131c2e 29px, #131c2e 30px),
                         repeating-linear-gradient(90deg, transparent, transparent 29px, #131c2e 29px, #131c2e 30px)`,
            opacity: 0.3
          }} />
          {/* Satellite terrain simulation */}
          <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <div style={{ position: 'relative', width: '90%', height: '90%' }}>
              <svg viewBox="0 0 600 400" style={{ width: '100%', height: '100%' }}>
                {/* Terrain blocks */}
                <rect x="0" y="0" width="600" height="400" fill="#0d1117"/>
                <rect x="50" y="50" width="120" height="80" fill="#1a2234" rx="4"/>
                <rect x="200" y="30" width="180" height="120" fill="#162036" rx="4"/>
                <rect x="420" y="60" width="130" height="100" fill="#1a2234" rx="4"/>
                <rect x="80" y="180" width="200" height="140" fill="#172235" rx="4"/>
                <rect x="350" y="200" width="160" height="120" fill="#1a2234" rx="4"/>
                
                {/* Water body */}
                {band === 'NDWI (Water)' && (
                  <ellipse cx="300" cy="350" rx="120" ry="30" fill="#0369a1" fillOpacity="0.6"/>
                )}
                
                {/* Vegetation */}
                {(band === 'NDVI (Veg)' || band === 'False Colour') && (
                  <>
                    <rect x="60" y="260" width="80" height="60" fill="#14532d" fillOpacity="0.6" rx="3"/>
                    <rect x="480" y="160" width="90" height="70" fill="#14532d" fillOpacity="0.5" rx="3"/>
                  </>
                )}

                {/* Road network prediction overlay */}
                {showPrediction && <>
                  <line x1="50" y1="200" x2="550" y2="200" stroke="#3b82f6" strokeWidth="3" opacity={opacity / 100}/>
                  <line x1="300" y1="50" x2="300" y2="380" stroke="#3b82f6" strokeWidth="3" opacity={opacity / 100}/>
                  <line x1="100" y1="100" x2="500" y2="320" stroke="#3b82f6" strokeWidth="2" opacity={opacity / 100}/>
                  <line x1="100" y1="320" x2="400" y2="100" stroke="#3b82f6" strokeWidth="2" opacity={opacity / 100}/>
                  {/* Critical segments */}
                  <line x1="250" y1="180" x2="350" y2="220" stroke="#ef4444" strokeWidth="4" opacity={(opacity / 100) * 0.9}/>
                  <line x1="150" y1="120" x2="290" y2="200" stroke="#ef4444" strokeWidth="3" opacity={(opacity / 100) * 0.8}/>
                </>}

                {/* Confidence heatmap */}
                {showConfidence && <>
                  <ellipse cx="300" cy="200" rx="80" ry="50" fill="#ef4444" fillOpacity="0.12"/>
                  <ellipse cx="150" cy="180" rx="60" ry="40" fill="#f97316" fillOpacity="0.08"/>
                  <ellipse cx="430" cy="190" rx="55" ry="35" fill="#22c55e" fillOpacity="0.06"/>
                </>}

                {/* Scale bar */}
                <line x1="470" y1="370" x2="570" y2="370" stroke="#4a6080" strokeWidth="1"/>
                <text x="510" y="365" textAnchor="middle" fill="#4a6080" fontSize="8">1 km</text>
              </svg>
            </div>
          </div>

          {/* Monsoon comparison label */}
          <div style={{ position: 'absolute', top: 12, left: 12, background: 'rgba(12,18,32,0.88)', border: '1px solid #1e2d4a', borderRadius: 6, padding: '6px 12px', fontSize: 10, color: '#60a5fa', fontWeight: 500 }}>
            {monsoon === 'pre' ? '📅 Pre-monsoon (Jan–May)' : '🌧 Post-monsoon (Oct–Dec)'}
          </div>

          {/* Controls */}
          <div style={{ position: 'absolute', top: 12, right: 12, display: 'flex', flexDirection: 'column', gap: 4 }}>
            {['+', '−', '⌂'].map((icon) => (
              <button key={icon} className="map-btn">{icon}</button>
            ))}
          </div>
        </div>
      </main>

      {/* ── Right: Model metrics ── */}
      <aside style={{ background: '#0c1220', borderLeft: '1px solid #1e2d4a', width: 260, flexShrink: 0, overflow: 'auto', padding: '12px 14px' }} className="panel-scroll">
        <SectionLabel text="Model performance" />

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6, marginBottom: 16 }}>
          <MetricCard val="0.847" variant="good" label="IoU score"         delta="Intersection/Union" />
          <MetricCard val="0.912" variant="good" label="Dice coefficient"  delta="F1 for segmentation" />
          <MetricCard val="88.4%" variant="good" label="Occlusion recall"  delta="Under cloud cover" />
          <MetricCard val="91.2%" variant="good" label="Precision"         delta="Road pixel accuracy" />
          <MetricCard val="134"   label="MST healed"          delta="Gap-filled edges" />
          <MetricCard val="99.3%" variant="good" label="Skeleton conn."    delta="Centerline quality" />
        </div>

        <SectionLabel text="Per-class metrics" />
        <div className="sim-panel" style={{ marginBottom: 12 }}>
          {[
            { cls: 'Road', iou: 0.847, dice: 0.912 },
            { cls: 'Non-road', iou: 0.921, dice: 0.959 },
          ].map((r) => (
            <div key={r.cls} style={{ marginBottom: 10 }}>
              <div style={{ fontSize: 10, color: '#64748b', marginBottom: 4 }}>{r.cls}</div>
              <div style={{ display: 'flex', gap: 6 }}>
                <div style={{ flex: 1, height: 4, background: '#1e2d4a', borderRadius: 2, overflow: 'hidden' }}>
                  <div style={{ width: `${r.iou * 100}%`, height: '100%', background: '#3b82f6', borderRadius: 2 }} />
                </div>
                <span style={{ fontSize: 9, color: '#64748b', width: 30 }}>IoU {r.iou}</span>
              </div>
            </div>
          ))}
        </div>

        <SectionLabel text="Pipeline stage" />
        <div className="sim-panel">
          <SimRow label="Phase 1 pretrain" value="Done ✓" color="grn" />
          <SimRow label="Phase 2 fine-tune" value="Done ✓" color="grn" />
          <SimRow label="Bengaluru inference" value="Done ✓" color="grn" />
          <SimRow label="Post-processing" value="Done ✓" color="grn" />
          <SimRow label="Graph construction" value="Done ✓" color="grn" />
        </div>
      </aside>
    </div>
  )
}
