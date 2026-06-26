// frontend/src/components/charts/MetricsPanel.tsx
// =================================================
// Resilience index cards + Fiedler gauge + betweenness bar chart.

import React from 'react'
import { useAppStore } from '@/store/appStore'
import {
  RadialBarChart, RadialBar, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, Tooltip, Cell,
} from 'recharts'
import { Activity, Network, Droplets, GitBranch } from 'lucide-react'

export default function MetricsPanel() {
  const report = useAppStore((s) => s.resilienceReport)
  const stats = useAppStore((s) => s.graphStats)
  const criticalNodes = useAppStore((s) => s.criticalNodes)

  if (!report && !stats) {
    return (
      <div className="card" style={{ minHeight: 80, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <span style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>Loading metrics…</span>
      </div>
    )
  }

  const fiedlerPct = report ? Math.min(report.fiedler_value * 100, 100) : 0
  const isHealthy = report?.is_healthy ?? true

  const topNodes = criticalNodes.slice(0, 8).map((n) => ({
    name: `#${n.rank}`,
    betweenness: parseFloat((n.betweenness * 100).toFixed(3)),
    flood: parseFloat((n.flood_risk_score * 100).toFixed(1)),
  }))

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      {/* Metric cards row */}
      <div className="metric-row">
        <MetricCard
          icon={<Activity size={16} color="var(--color-primary)" />}
          label="Fiedler Value (λ₂)"
          value={report ? report.fiedler_value.toFixed(4) : '—'}
          sub={isHealthy ? '✓ Network healthy' : '⚠ Near disconnection'}
          subColor={isHealthy ? 'var(--color-success)' : 'var(--color-danger)'}
        />
        <MetricCard
          icon={<Network size={16} color="var(--color-primary)" />}
          label="Road Junctions"
          value={stats?.n_nodes.toLocaleString() ?? '—'}
          sub={`${stats?.n_edges.toLocaleString() ?? '—'} segments`}
        />
        <MetricCard
          icon={<GitBranch size={16} color="var(--color-primary)" />}
          label="Network Length"
          value={stats ? `${stats.total_length_km.toFixed(0)} km` : '—'}
          sub={`${stats?.n_components ?? '—'} component(s)`}
        />
        <MetricCard
          icon={<Droplets size={16} color="var(--color-warning)" />}
          label="Giant Component"
          value={report ? `${(report.giant_component_ratio * 100).toFixed(1)}%` : '—'}
          sub="of nodes reachable"
        />
      </div>

      {/* Betweenness bar chart */}
      {topNodes.length > 0 && (
        <div className="card" style={{ padding: '16px 20px' }}>
          <div className="card-title">Top Critical Junctions — Betweenness Centrality</div>
          <ResponsiveContainer width="100%" height={120}>
            <BarChart data={topNodes} margin={{ top: 4, right: 4, bottom: 0, left: -20 }}>
              <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: '#94a3b8', fontSize: 10 }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ background: '#0a1628', border: '1px solid rgba(0,212,255,0.2)', borderRadius: 8 }}
                labelStyle={{ color: '#e2e8f0' }}
                itemStyle={{ color: '#00d4ff' }}
              />
              <Bar dataKey="betweenness" radius={[3, 3, 0, 0]}>
                {topNodes.map((_, i) => (
                  <Cell key={i} fill={i < 3 ? '#ef4444' : i < 6 ? '#f59e0b' : '#00d4ff'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  )
}

function MetricCard({
  icon, label, value, sub, subColor = 'var(--text-muted)',
}: {
  icon: React.ReactNode
  label: string
  value: string
  sub: string
  subColor?: string
}) {
  return (
    <div className="card">
      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 8 }}>
        {icon}
        <span className="card-title" style={{ margin: 0 }}>{label}</span>
      </div>
      <div className="card-value" style={{ fontSize: '1.5rem' }}>{value}</div>
      <div style={{ fontSize: '0.75rem', color: subColor, marginTop: 4 }}>{sub}</div>
    </div>
  )
}
