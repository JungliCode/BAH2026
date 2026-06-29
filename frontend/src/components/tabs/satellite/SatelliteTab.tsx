import React, { useState } from 'react';
import { MapContainer, TileLayer, Polyline, Circle, CircleMarker } from 'react-leaflet';
import { MetricCard, Toggle, SectionLabel, SimRow } from '@/components/shared';
import 'leaflet/dist/leaflet.css';
import '@/components/shared/shared.css';

const SOURCES = [
  { id: 'cartosat', label: 'Cartosat-3', res: '0.25m', date: '2026-01-15' },
  { id: 'sentinel', label: 'Sentinel-2', res: '10m',   date: '2026-02-08' },
  { id: 'liss4',    label: 'LISS-IV',    res: '5.8m',  date: '2026-01-28' },
];

const BANDS = ['True Colour', 'NDWI (Water)', 'NDVI (Veg)', 'False Colour'];

// Simplified road network coordinates for overlay
const ROADS = [
  [[13.0358, 77.5978], [12.9766, 77.5726], [12.9176, 77.6244]], // North-South
  [[12.9404, 77.5293], [12.9766, 77.5726], [12.9784, 77.6408], [12.9562, 77.7011]], // East-West
];

const CRITICAL_ROADS = [
  [[12.9766, 77.5726], [12.9352, 77.6246], [12.9176, 77.6244]],
];

export default function SatelliteTab() {
  const [source, setSource] = useState('sentinel');
  const [band, setBand] = useState('True Colour');
  const [showPrediction, setShowPrediction] = useState(true);
  const [showConfidence, setShowConfidence] = useState(false);
  const [opacity, setOpacity] = useState(70);
  const [monsoon, setMonsoon] = useState<'pre' | 'post'>('post');

  const currentSource = SOURCES.find((s) => s.id === source)!;

  // Simulate band combinations using CSS filters on the Leaflet tile layer
  const getBandFilterClass = () => {
    switch (band) {
      case 'NDWI (Water)':
        return 'map-filter-ndwi';
      case 'NDVI (Veg)':
        return 'map-filter-ndvi';
      case 'False Colour':
        return 'map-filter-false-colour';
      default:
        return '';
    }
  };

  return (
    <div style={{ display: 'flex', flex: 1, overflow: 'hidden', minHeight: 0 }}>

      {/* ── Left: Source selector + options ── */}
      <aside style={{ background: 'var(--bg-panel)', borderRight: '1px solid var(--border-panel)', width: 260, flexShrink: 0, overflow: 'auto', padding: '12px 14px' }} className="panel-scroll">

        <SectionLabel text="Data source" />
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginBottom: 16 }}>
          {SOURCES.map((s) => (
            <button key={s.id}
              onClick={() => setSource(s.id)}
              style={{
                background: source === s.id ? 'rgba(14, 165, 233, 0.1)' : 'var(--bg-card)',
                border: `1px solid ${source === s.id ? 'var(--brand-blue-dim)' : 'var(--border-panel)'}`,
                borderRadius: 8, padding: '8px 10px', cursor: 'pointer',
                textAlign: 'left', transition: 'all 0.12s', color: 'inherit', fontFamily: 'inherit',
              }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: 12, fontWeight: 600, color: source === s.id ? 'var(--brand-blue-dim)' : 'var(--text-secondary)' }}>{s.label}</span>
                <span style={{ fontSize: 10, color: 'var(--text-dim)', fontFamily: 'monospace' }}>{s.res}</span>
              </div>
              <div style={{ fontSize: 10, color: 'var(--text-dim)', marginTop: 2 }}>Captured: {s.date}</div>
            </button>
          ))}
        </div>

        <SectionLabel text="Band combination" />
        <div className="filter-row" style={{ marginBottom: 16, display: 'flex', flexWrap: 'wrap', gap: 6 }}>
          {BANDS.map((b) => (
            <button key={b} className={`filter-chip ${band === b ? 'active' : ''}`} onClick={() => setBand(b)}>{b}</button>
          ))}
        </div>

        <SectionLabel text="Overlay options" />
        <div className="panel-section" style={{ background: 'var(--bg-card)', borderRadius: 8, padding: '10px 12px', border: '1px solid var(--border-panel)', marginBottom: 12 }}>
          <div className="layer-row" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
            <span style={{ fontSize: 12, color: 'var(--text-secondary)', fontWeight: 500 }}>SegFormer prediction</span>
            <Toggle on={showPrediction} onChange={() => setShowPrediction(!showPrediction)} />
          </div>
          <div className="layer-row" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
            <span style={{ fontSize: 12, color: 'var(--text-secondary)', fontWeight: 500 }}>Confidence heatmap</span>
            <Toggle on={showConfidence} onChange={() => setShowConfidence(!showConfidence)} />
          </div>
          <div style={{ marginTop: 10 }}>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4 }}>Overlay opacity: {opacity}%</div>
            <input type="range" min={10} max={100} value={opacity} onChange={(e) => setOpacity(Number(e.target.value))}
              style={{ width: '100%', accentColor: 'var(--brand-blue-dim)' }} />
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

      {/* ── Center: Leaflet Satellite Viewer ── */}
      <main style={{ flex: 1, position: 'relative', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        
        {/* Image header */}
        <div style={{ padding: '10px 16px', background: 'var(--bg-panel)', borderBottom: '1px solid var(--border-panel)', display: 'flex', alignItems: 'center', gap: 16, flexShrink: 0, zIndex: 10 }}>
          <span style={{ fontSize: 11, color: 'var(--brand-blue-dim)', fontWeight: 700 }}>{currentSource.label}</span>
          <span style={{ fontSize: 11, color: 'var(--text-secondary)', fontWeight: 500 }}>{band}</span>
          <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>Bengaluru, Karnataka</span>
          <span style={{ fontSize: 11, color: 'var(--text-muted)', fontFamily: 'monospace' }}>12.97°N 77.59°E</span>
          <span style={{ fontSize: 10, color: 'var(--text-dim)', marginLeft: 'auto' }}>Resolution: {currentSource.res}</span>
          <span style={{ fontSize: 10, color: 'var(--text-dim)' }}>Date: {currentSource.date}</span>
        </div>

        {/* Real Leaflet Map with Band Filters */}
        <div style={{ flex: 1, position: 'relative' }}>
          <MapContainer 
            center={[12.9716, 77.5946]} 
            zoom={12} 
            style={{ width: '100%', height: '100%', background: '#090d16' }}
            zoomControl={false}
          >
            <TileLayer
              attribution='Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community'
              url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
              className={getBandFilterClass()}
            />

            {/* Simulated Road Prediction Overlay */}
            {showPrediction && (
              <>
                {ROADS.map((road, idx) => (
                  <Polyline key={idx} positions={road as any} color="var(--brand-blue)" weight={3} opacity={opacity / 100} />
                ))}
                {CRITICAL_ROADS.map((road, idx) => (
                  <Polyline key={idx} positions={road as any} color="var(--red)" weight={4} opacity={(opacity / 100) * 0.9} />
                ))}
              </>
            )}

            {/* Confidence Heatmap Overlay */}
            {showConfidence && (
              <>
                <Circle center={[12.9716, 77.5946]} radius={1500} fillColor="var(--red)" fillOpacity={0.15} stroke={false} />
                <Circle center={[12.9176, 77.6244]} radius={2000} fillColor="var(--orange)" fillOpacity={0.12} stroke={false} />
                <Circle center={[13.0358, 77.5978]} radius={1800} fillColor="var(--green)" fillOpacity={0.1} stroke={false} />
              </>
            )}
          </MapContainer>

          {/* Monsoon comparison label */}
          <div style={{ position: 'absolute', top: 12, left: 12, background: 'rgba(9, 13, 22, 0.85)', border: '1px solid rgba(255, 255, 255, 0.15)', borderRadius: 6, padding: '6px 12px', fontSize: 10, color: '#ffffff', fontWeight: 600, zIndex: 1000 }}>
            {monsoon === 'pre' ? '📅 Pre-monsoon (Jan–May)' : '🌧 Post-monsoon (Oct–Dec)'}
          </div>
        </div>
      </main>

      {/* ── Right: Model metrics ── */}
      <aside style={{ background: 'var(--bg-panel)', borderLeft: '1px solid var(--border-panel)', width: 260, flexShrink: 0, overflow: 'auto', padding: '12px 14px' }} className="panel-scroll">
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
              <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 4 }}>{r.cls}</div>
              <div style={{ display: 'flex', gap: 6 }}>
                <div style={{ flex: 1, height: 4, background: 'var(--border-panel)', borderRadius: 2, overflow: 'hidden' }}>
                  <div style={{ width: `${r.iou * 100}%`, height: '100%', background: 'var(--brand-blue-dim)', borderRadius: 2 }} />
                </div>
                <span style={{ fontSize: 9, color: 'var(--text-muted)', width: 30 }}>IoU {r.iou}</span>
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
  );
}
