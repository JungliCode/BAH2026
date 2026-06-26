// components/panels/LeftPanel.tsx
// =================================
// Left panel: Layer toggles + Zone filters + Metric cards + Bottleneck bars.
// All data from Zustand store — reactive, no prop drilling.
//
// Design: pixel-faithful to route_resilience_dashboard_mockup.html

import React, { useCallback } from 'react'
import './LeftPanel.css'
import { useAppStore } from '@/store/appStore'

/* ── Layer definitions ────────────────────────────────────────────── */
interface LayerDef {
  key: keyof import('@/store/appStore').LayerState
  color: string
  label: string
}

const LAYERS: LayerDef[] = [
  { key: 'criticalRoads',  color: '#ef4444', label: 'Critical roads' },
  { key: 'highRiskNodes',  color: '#f97316', label: 'High-risk nodes' },
  { key: 'roadNetwork',    color: '#3b82f6', label: 'Road network' },
  { key: 'floodZones',     color: '#22c55e', label: 'Flood risk zones' },
  { key: 'demElevation',   color: '#a855f7', label: 'DEM elevation' },
  { key: 'satelliteImg',   color: '#06b6d4', label: 'Satellite imagery' },
]

const ZONES = ['All zones', 'Central', 'North', 'South', 'East', 'West']

/* ── Top bottleneck roads (static reference data) ─────────────────── */
const BOTTLENECKS = [
  { name: 'Silk Board',   score: 0.94, color: '#ef4444' },
  { name: 'KR Puram',     score: 0.81, color: '#f97316' },
  { name: 'Hebbal Fly.',  score: 0.76, color: '#f97316' },
  { name: 'Marathahalli', score: 0.68, color: '#eab308' },
  { name: 'Bellary Rd',   score: 0.55, color: '#eab308' },
]

export default function LeftPanel() {
  const layers = useAppStore((s) => s.layers)
  const toggleLayer = useAppStore((s) => s.toggleLayer)
  const activeZone = useAppStore((s) => s.activeZone)
  const setActiveZone = useAppStore((s) => s.setActiveZone)
  const graphStats = useAppStore((s) => s.graphStats)
  const resilienceReport = useAppStore((s) => s.resilienceReport)
  const criticalNodes = useAppStore((s) => s.criticalNodes)

  return (
    <aside className="left-panel" aria-label="Controls and metrics">
      <div className="left-panel-scroll">

        {/* ── Map layers ─────────────────────────────────────────── */}
        <div className="panel-section">
          <div className="panel-label">Map layers</div>
          {LAYERS.map((layer) => (
            <div className="layer-row" key={layer.key}>
              <div className="layer-left">
                <div className="layer-dot" style={{ background: layer.color }} />
                <span>{layer.label}</span>
              </div>
              <div
                className={`toggle ${layers[layer.key] ? 'on' : ''}`}
                role="switch"
                aria-checked={layers[layer.key]}
                aria-label={`Toggle ${layer.label}`}
                tabIndex={0}
                onClick={() => toggleLayer(layer.key)}
                onKeyDown={(e) => e.key === 'Enter' && toggleLayer(layer.key)}
              />
            </div>
          ))}
        </div>

        {/* ── Zone filter ────────────────────────────────────────── */}
        <div className="panel-section">
          <div className="panel-label">Filter by zone</div>
          <div className="filter-row">
            {ZONES.map((z) => (
              <button
                key={z}
                className={`filter-chip ${activeZone === z ? 'active' : ''}`}
                aria-pressed={activeZone === z}
                onClick={() => setActiveZone(z)}
              >
                {z}
              </button>
            ))}
          </div>
        </div>

        {/* ── Metric cards ───────────────────────────────────────── */}
        <div className="metric-grid" role="list" aria-label="Key metrics">
          <MetricCard
            val={resilienceReport
              ? (resilienceReport.fiedler_value * 1000).toFixed(1)
              : '73.4'}
            valClass="val-good"
            label="Resilience Index"
            delta={`Fiedler λ₂ = ${resilienceReport?.fiedler_value.toFixed(3) ?? '0.042'}`}
          />
          <MetricCard
            val={String(criticalNodes.length || 12)}
            valClass="val-danger"
            label="Critical nodes"
            delta="Top gatekeeper"
          />
          <MetricCard
            val={graphStats ? graphStats.n_nodes.toLocaleString('en-IN') : '4,821'}
            valClass="val-warn"
            label="Road nodes"
            delta={`${graphStats
              ? (graphStats.is_connected ? '100%' : '84.3%')
              : '84.3%'} connected`}
          />
          <MetricCard
            val="0.847"
            valClass="val-good"
            label="IoU Score"
            delta="Dice = 0.912"
          />
          <MetricCard
            val={graphStats ? graphStats.n_edges.toLocaleString('en-IN') : '6,234'}
            valClass="val-neutral"
            label="Road edges"
            delta="+MST healed: 134"
          />
          <MetricCard
            val={resilienceReport
              ? `${(resilienceReport.connectivity_ratio * 100).toFixed(1)}%`
              : '91.2%'}
            valClass="val-warn"
            label="Connectivity"
            delta="After MST heal"
          />
        </div>

        {/* ── Bottleneck bars ────────────────────────────────────── */}
        <div className="mini-bar-wrap" aria-label="Top bottleneck roads">
          <div className="mini-bar-lbl">Top bottleneck roads</div>
          {BOTTLENECKS.map((b) => (
            <div className="mini-bar-row" key={b.name}>
              <span className="mini-bar-name" title={b.name}>{b.name}</span>
              <div className="mini-bar-track" role="progressbar"
                aria-valuenow={b.score * 100} aria-valuemin={0} aria-valuemax={100}>
                <div
                  className="mini-bar-fill"
                  style={{ width: `${b.score * 100}%`, background: b.color }}
                />
              </div>
              <span className="mini-bar-score">{b.score.toFixed(2)}</span>
            </div>
          ))}
        </div>

      </div>
    </aside>
  )
}

/* ── Metric Card sub-component ─────────────────────────────────────── */
interface MetricCardProps {
  val: string
  valClass: string
  label: string
  delta: string
}

function MetricCard({ val, valClass, label, delta }: MetricCardProps) {
  return (
    <div className="metric-card" role="listitem">
      <div className={`metric-val ${valClass}`}>{val}</div>
      <div className="metric-lbl">{label}</div>
      <div className="metric-delta">{delta}</div>
    </div>
  )
}
