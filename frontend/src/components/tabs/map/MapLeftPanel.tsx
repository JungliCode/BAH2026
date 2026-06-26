// tabs/map/MapLeftPanel.tsx
// Layer toggles, zone filters, metric cards, bottleneck bars

import React from 'react'
import { useAppStore } from '@/store/appStore'
import { useGraphStats } from '@/api/graph.api'
import { useResilienceReport } from '@/api/analysis.api'
import { MetricCard, MiniBarChart, Toggle, FilterChip, SectionLabel } from '@/components/shared'
import '@/components/shared/shared.css'

const LAYERS = [
  { key: 'criticalRoads',  color: '#ef4444', label: 'Critical roads' },
  { key: 'highRiskNodes',  color: '#f97316', label: 'High-risk nodes' },
  { key: 'roadNetwork',    color: '#3b82f6', label: 'Road network' },
  { key: 'floodZones',     color: '#22c55e', label: 'Flood risk zones' },
  { key: 'demElevation',   color: '#a855f7', label: 'DEM elevation' },
  { key: 'satelliteImg',   color: '#06b6d4', label: 'Satellite imagery' },
] as const

const ZONES = ['All zones', 'Central', 'North', 'South', 'East', 'West']

const BOTTLENECKS = [
  { name: 'Silk Board',   score: 0.94, color: '#ef4444' },
  { name: 'KR Puram',     score: 0.81, color: '#f97316' },
  { name: 'Hebbal Fly.',  score: 0.76, color: '#f97316' },
  { name: 'Marathahalli', score: 0.68, color: '#eab308' },
  { name: 'Bellary Rd',   score: 0.55, color: '#eab308' },
]

export default function MapLeftPanel() {
  const layers = useAppStore((s) => s.layers)
  const toggleLayer = useAppStore((s) => s.toggleLayer)
  const activeZone = useAppStore((s) => s.activeZone)
  const setActiveZone = useAppStore((s) => s.setActiveZone)

  const { data: stats } = useGraphStats()
  const { data: report } = useResilienceReport()

  const ri = report ? (report.fiedler_value * 1000).toFixed(1) : '73.4'
  const conn = report ? `${(report.connectivity_ratio * 100).toFixed(1)}%` : '91.2%'

  return (
    <aside style={{ background: '#0c1220', borderRight: '1px solid #1e2d4a', width: 260, flexShrink: 0, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      <div style={{ flex: 1, overflowY: 'auto' }} className="panel-scroll">

        {/* Layer toggles */}
        <div className="panel-section">
          <SectionLabel text="Map layers" />
          {LAYERS.map((L) => (
            <div className="layer-row" key={L.key}>
              <div className="layer-left">
                <div className="layer-dot" style={{ background: L.color }} />
                <span>{L.label}</span>
              </div>
              <Toggle on={layers[L.key]} onChange={() => toggleLayer(L.key)} label={L.label} />
            </div>
          ))}
        </div>

        {/* Zone filter */}
        <div className="panel-section">
          <SectionLabel text="Filter by zone" />
          <div className="filter-row">
            {ZONES.map((z) => (
              <FilterChip key={z} label={z} active={activeZone === z} onClick={() => setActiveZone(z)} />
            ))}
          </div>
        </div>

        {/* Metric cards */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6, padding: '12px 14px' }}>
          <MetricCard val={ri}                                          variant="good"    label="Resilience Index"  delta={`Fiedler λ₂ = ${report?.fiedler_value.toFixed(3) ?? '0.042'}`} />
          <MetricCard val="12"                                          variant="danger"  label="Critical nodes"    delta="Top gatekeeper" />
          <MetricCard val={stats?.n_nodes.toLocaleString('en-IN') ?? '4,821'} variant="warn" label="Road nodes" delta={`${conn} connected`} />
          <MetricCard val="0.847"                                       variant="good"    label="IoU Score"         delta="Dice = 0.912" />
          <MetricCard val={stats?.n_edges.toLocaleString('en-IN') ?? '6,234'} label="Road edges" delta="+MST healed: 134" />
          <MetricCard val={conn}                                        variant="warn"    label="Connectivity"      delta="After MST heal" />
        </div>

        {/* Bottleneck bars */}
        <div className="panel-section" style={{ borderBottom: 'none' }}>
          <SectionLabel text="Top bottleneck roads" />
          <MiniBarChart bars={BOTTLENECKS} />
        </div>

      </div>
    </aside>
  )
}
