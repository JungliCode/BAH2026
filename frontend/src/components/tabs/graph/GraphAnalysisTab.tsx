// tabs/graph/GraphAnalysisTab.tsx — Full-width 3-column graph analytics view

import React, { useState } from 'react'
import { useResilienceReport, useCentrality } from '@/api/analysis.api'
import { useGraphStats } from '@/api/graph.api'
import { MetricCard, GaugeRing, LoadingPane, SectionLabel } from '@/components/shared'
import '@/components/shared/shared.css'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  LineChart, Line, CartesianGrid, Legend,
  RadarChart, Radar, PolarGrid, PolarAngleAxis,
} from 'recharts'

// Mock centrality data for demo when backend is not running
const MOCK_CENTRALITY = [
  { name: 'Silk Board', betweenness: 0.94, closeness: 0.72, eigenvector: 0.88 },
  { name: 'KR Puram',   betweenness: 0.81, closeness: 0.65, eigenvector: 0.74 },
  { name: 'Hebbal',     betweenness: 0.76, closeness: 0.61, eigenvector: 0.68 },
  { name: 'Maratha.',   betweenness: 0.68, closeness: 0.55, eigenvector: 0.59 },
  { name: 'Bellary Rd', betweenness: 0.55, closeness: 0.51, eigenvector: 0.48 },
  { name: 'Koramangala', betweenness: 0.49, closeness: 0.49, eigenvector: 0.42 },
  { name: 'Whitefield', betweenness: 0.42, closeness: 0.44, eigenvector: 0.38 },
  { name: 'Electronic City', betweenness: 0.38, closeness: 0.41, eigenvector: 0.32 },
]

const MOCK_HISTORY = [
  { t: '07:00', fiedler: 0.038 }, { t: '08:00', fiedler: 0.035 },
  { t: '09:00', fiedler: 0.042 }, { t: '10:00', fiedler: 0.047 },
  { t: '11:00', fiedler: 0.044 }, { t: '12:00', fiedler: 0.051 },
  { t: '13:00', fiedler: 0.048 }, { t: '14:00', fiedler: 0.042 },
]

const TT_STYLE = { background: '#0a0e1a', border: '1px solid #1e2d4a', borderRadius: 6, fontSize: 11 }
const TT_LABEL = { color: '#94a3b8' }

export default function GraphAnalysisTab() {
  const [metric, setMetric] = useState<'betweenness' | 'closeness' | 'eigenvector'>('betweenness')
  const { data: report } = useResilienceReport()
  const { data: stats } = useGraphStats()
  const { data: centralityData, isLoading } = useCentrality(metric, 20)

  const bars = centralityData?.nodes
    ? centralityData.nodes.slice(0, 8).map((n: any) => ({
        name: n.name ?? n.node_id.slice(0, 10),
        value: parseFloat(n[metric].toFixed(3)),
      }))
    : MOCK_CENTRALITY.map((n) => ({ name: n.name, value: n[metric] }))

  const radarData = MOCK_CENTRALITY.slice(0, 6).map((n) => ({
    subject: n.name,
    A: Math.round(n.betweenness * 100),
    B: Math.round(n.closeness * 100),
    C: Math.round(n.eigenvector * 100),
  }))

  return (
    <div style={{ display: 'flex', flex: 1, overflow: 'hidden', minHeight: 0 }}>

      {/* ── Left: Graph Health Stats ── */}
      <aside style={{ background: '#0c1220', borderRight: '1px solid #1e2d4a', width: 260, flexShrink: 0, overflow: 'auto', padding: '12px 14px' }} className="panel-scroll">
        <SectionLabel text="Network health" />

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6, marginBottom: 16 }}>
          <MetricCard val={stats?.n_nodes.toLocaleString('en-IN') ?? '4,821'} label="Junctions" delta="Road nodes" />
          <MetricCard val={stats?.n_edges.toLocaleString('en-IN') ?? '6,234'} label="Segments" delta="Road edges" />
          <MetricCard val={report?.fiedler_value.toFixed(4) ?? '0.0421'} variant={report?.is_healthy ? 'good' : 'danger'} label="Fiedler λ₂" delta="Algebraic connectivity" />
          <MetricCard val={`${report ? (report.giant_component_ratio * 100).toFixed(1) : 98.0}%`} variant="good" label="Giant component" delta="Fraction reachable" />
          <MetricCard val={stats?.avg_degree.toFixed(2) ?? '2.58'} label="Avg degree" delta="Connections/node" />
          <MetricCard val={report?.n_components ?? 1} label="Components" delta={report?.n_components === 1 ? 'Fully connected' : 'Disconnected parts'} />
          <MetricCard val={`${stats?.total_length_km.toFixed(0) ?? 892} km`} variant="blue" label="Road length" delta="Total network" />
          <MetricCard val={report?.global_efficiency.toFixed(3) ?? '0.571'} variant="good" label="Global efficiency" delta="Reachability score" />
        </div>

        <SectionLabel text="Fiedler λ₂ history" />
        <ResponsiveContainer width="100%" height={120}>
          <LineChart data={MOCK_HISTORY} margin={{ top: 4, right: 4, bottom: 0, left: -30 }}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1e2d4a" />
            <XAxis dataKey="t" tick={{ fill: '#4a6080', fontSize: 9 }} axisLine={false} tickLine={false} />
            <YAxis tick={{ fill: '#4a6080', fontSize: 9 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={TT_STYLE} labelStyle={TT_LABEL} />
            <Line type="monotone" dataKey="fiedler" stroke="#22c55e" strokeWidth={1.5} dot={false} />
          </LineChart>
        </ResponsiveContainer>

        <div style={{ marginTop: 12 }}>
          <SectionLabel text="Alert thresholds" />
          <div className="sim-panel" style={{ padding: '8px 10px' }}>
            <div className="sim-row" style={{ fontSize: 10 }}>
              <span className="sim-lbl">Critical λ₂</span>
              <span className="sim-val red">&lt; 0.01</span>
            </div>
            <div className="sim-row" style={{ fontSize: 10 }}>
              <span className="sim-lbl">Warning λ₂</span>
              <span className="sim-val" style={{ color: '#fbbf24' }}>&lt; 0.03</span>
            </div>
            <div className="sim-row" style={{ fontSize: 10 }}>
              <span className="sim-lbl">Current λ₂</span>
              <span className="sim-val grn">{report?.fiedler_value.toFixed(4) ?? '0.0421'}</span>
            </div>
          </div>
        </div>
      </aside>

      {/* ── Center: Charts ── */}
      <main style={{ flex: 1, background: '#0d1117', overflow: 'auto', padding: 20, display: 'flex', flexDirection: 'column', gap: 20 }} className="panel-scroll">
        
        {/* Metric selector */}
        <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
          <span style={{ fontSize: 11, color: '#4a6080' }}>Centrality metric:</span>
          {(['betweenness', 'closeness', 'eigenvector'] as const).map((m) => (
            <button key={m} className={`filter-chip ${metric === m ? 'active' : ''}`} onClick={() => setMetric(m)}>
              {m.charAt(0).toUpperCase() + m.slice(1)}
            </button>
          ))}
        </div>

        {/* Betweenness bar chart */}
        <div style={{ background: '#0c1220', border: '1px solid #1e2d4a', borderRadius: 8, padding: '14px 16px' }}>
          <div style={{ fontSize: 11, color: '#64748b', marginBottom: 12, fontWeight: 500 }}>
            Top-8 Junctions — {metric.charAt(0).toUpperCase() + metric.slice(1)} Centrality
            {isLoading && <span style={{ color: '#4a6080', marginLeft: 8 }}>updating…</span>}
          </div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={bars} margin={{ top: 4, right: 4, bottom: 0, left: -20 }}>
              <CartesianGrid strokeDasharray="2 2" stroke="#1e2d4a" />
              <XAxis dataKey="name" tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: '#64748b', fontSize: 10 }} axisLine={false} tickLine={false} domain={[0, 1]} />
              <Tooltip contentStyle={TT_STYLE} labelStyle={TT_LABEL} />
              <Bar dataKey="value" name={metric} radius={[3, 3, 0, 0]}
                fill="url(#barGrad)" />
              <defs>
                <linearGradient id="barGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#ef4444" />
                  <stop offset="60%" stopColor="#f97316" />
                  <stop offset="100%" stopColor="#eab308" />
                </linearGradient>
              </defs>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Multi-metric radar chart */}
        <div style={{ background: '#0c1220', border: '1px solid #1e2d4a', borderRadius: 8, padding: '14px 16px' }}>
          <div style={{ fontSize: 11, color: '#64748b', marginBottom: 12, fontWeight: 500 }}>Multi-centrality Comparison (Top 6 nodes)</div>
          <ResponsiveContainer width="100%" height={220}>
            <RadarChart data={radarData} margin={{ top: 10, right: 20, bottom: 10, left: 20 }}>
              <PolarGrid stroke="#1e2d4a" />
              <PolarAngleAxis dataKey="subject" tick={{ fill: '#4a6080', fontSize: 9 }} />
              <Radar name="Betweenness" dataKey="A" stroke="#ef4444" fill="#ef4444" fillOpacity={0.12} />
              <Radar name="Closeness" dataKey="B" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.12} />
              <Radar name="Eigenvector" dataKey="C" stroke="#22c55e" fill="#22c55e" fillOpacity={0.12} />
              <Legend wrapperStyle={{ fontSize: 10, color: '#64748b' }} />
              <Tooltip contentStyle={TT_STYLE} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </main>

      {/* ── Right: Network health gauge ── */}
      <aside style={{ background: '#0c1220', borderLeft: '1px solid #1e2d4a', width: 260, flexShrink: 0, overflow: 'auto', padding: '12px 14px' }} className="panel-scroll">
        <SectionLabel text="Resilience gauge" />
        <div className="resilience-gauge" style={{ marginBottom: 12 }}>
          <div className="gauge-title">Network algebraic connectivity</div>
          <GaugeRing
            score={report ? Math.min(report.fiedler_value * 1000, 100) : 73}
            color={report?.is_healthy ? '#22c55e' : '#ef4444'}
            stats={[
              { val: report?.fiedler_value.toFixed(4) ?? '0.0421', label: 'Fiedler λ₂' },
              { val: report ? `${(report.giant_component_ratio * 100).toFixed(1)}%` : '98.0%', label: 'Giant component' },
              { val: report?.avg_clustering.toFixed(3) ?? '0.234', label: 'Avg clustering' },
              { val: report?.global_efficiency.toFixed(3) ?? '0.571', label: 'Global efficiency' },
            ]}
          />
        </div>

        <SectionLabel text="Laplacian spectrum" />
        <div style={{ background: '#111827', border: '1px solid #1e2d4a', borderRadius: 8, padding: '10px 12px', marginBottom: 10 }}>
          {[0.0, 0.042, 0.087, 0.134, 0.219, 0.347].map((v, i) => (
            <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 5 }}>
              <span style={{ fontSize: 9, color: '#3d5470', width: 20, fontFamily: 'monospace' }}>λ{i+1}</span>
              <div style={{ flex: 1, height: 4, background: '#1e2d4a', borderRadius: 2, overflow: 'hidden' }}>
                <div style={{ width: `${(v / 0.4) * 100}%`, height: '100%', background: i === 1 ? '#22c55e' : '#3b82f6', borderRadius: 2 }} />
              </div>
              <span style={{ fontSize: 9, color: '#64748b', fontFamily: 'monospace', width: 36, textAlign: 'right' }}>{v.toFixed(3)}</span>
            </div>
          ))}
          <div style={{ fontSize: 9, color: '#3d5470', marginTop: 6 }}>λ₂ = Fiedler value (connectivity measure)</div>
        </div>

        <SectionLabel text="Degree distribution" />
        <ResponsiveContainer width="100%" height={100}>
          <BarChart data={[1,2,3,4,5,6,7,8].map((d) => ({ d, count: Math.floor(Math.random() * 800 + 50) }))} margin={{ top: 4, right: 0, bottom: 0, left: -30 }}>
            <XAxis dataKey="d" tick={{ fill: '#4a6080', fontSize: 9 }} axisLine={false} tickLine={false} />
            <YAxis tick={{ fill: '#4a6080', fontSize: 8 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={TT_STYLE} labelStyle={TT_LABEL} />
            <Bar dataKey="count" name="Nodes" fill="#1d4ed8" radius={[2,2,0,0]} />
          </BarChart>
        </ResponsiveContainer>
      </aside>
    </div>
  )
}
