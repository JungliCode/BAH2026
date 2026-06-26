// frontend/src/components/simulation/SimulationPanel.tsx
// ========================================================
// Right sidebar showing simulation controls, gatekeeper list, and results.

import React from 'react'
import { useAppStore } from '@/store/appStore'
import { AlertTriangle, ChevronRight, Loader2, Shield, Zap } from 'lucide-react'

interface SimulationPanelProps {
  onSimulate?: (nodeId: string) => void
}

export default function SimulationPanel({ onSimulate }: SimulationPanelProps) {
  const criticalNodes = useAppStore((s) => s.criticalNodes)
  const selectedNode = useAppStore((s) => s.selectedNode)
  const setSelectedNode = useAppStore((s) => s.setSelectedNode)
  const simulationResult = useAppStore((s) => s.simulationResult)
  const simulating = useAppStore((s) => s.simulating)

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16, overflow: 'auto' }}>
      {/* Header */}
      <div className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
          <Shield size={16} color="var(--color-primary)" />
          <span style={{ fontWeight: 600, fontSize: '0.875rem' }}>Stress Simulation</span>
        </div>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', lineHeight: 1.5 }}>
          Click a junction on the map or select from the gatekeeper list to simulate its removal.
          The Fiedler value drop indicates network degradation severity.
        </p>
        {simulating && (
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 12, color: 'var(--color-warning)' }}>
            <Loader2 size={14} className="animate-pulse" />
            <span style={{ fontSize: '0.8rem' }}>Computing impact…</span>
          </div>
        )}
      </div>

      {/* Simulation Result */}
      {simulationResult && (
        <div className="card" style={{
          borderColor: simulationResult.fiedler_drop > 0.05 ? 'var(--color-danger)' : 'var(--border)',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
            <Zap size={16} color={simulationResult.fiedler_drop > 0.05 ? 'var(--color-danger)' : 'var(--color-warning)'} />
            <span style={{ fontWeight: 600, fontSize: '0.875rem' }}>Removal Impact</span>
            {simulationResult.fiedler_drop > 0.05 && (
              <span className="badge badge-danger">CRITICAL</span>
            )}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
            <ResultMetric
              label="Fiedler Drop"
              value={`${(simulationResult.fiedler_drop * 100).toFixed(2)}%`}
              color={simulationResult.fiedler_drop > 0.05 ? 'var(--color-danger)' : 'var(--color-warning)'}
            />
            <ResultMetric
              label="Path Length ↑"
              value={`+${simulationResult.path_length_increase_pct.toFixed(1)}%`}
              color="var(--color-warning)"
            />
            <ResultMetric
              label="Components"
              value={`${simulationResult.n_components_before} → ${simulationResult.n_components_after}`}
              color={simulationResult.n_components_after > simulationResult.n_components_before ? 'var(--color-danger)' : 'var(--color-success)'}
            />
            <ResultMetric
              label="Isolated Nodes"
              value={String(simulationResult.disconnected_nodes.length)}
              color={simulationResult.disconnected_nodes.length > 0 ? 'var(--color-danger)' : 'var(--color-success)'}
            />
          </div>

          <div style={{ marginTop: 12, padding: '8px 12px', background: 'rgba(0,0,0,0.2)', borderRadius: 6, fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            λ₂ before: <strong>{simulationResult.fiedler_before.toFixed(4)}</strong>
            &nbsp;→&nbsp;after: <strong style={{ color: 'var(--color-danger)' }}>{simulationResult.fiedler_after.toFixed(4)}</strong>
          </div>
        </div>
      )}

      {/* Gatekeeper list */}
      <div className="card" style={{ flex: 1 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
          <AlertTriangle size={16} color="var(--color-warning)" />
          <span style={{ fontWeight: 600, fontSize: '0.875rem' }}>Critical Junctions</span>
          <span className="badge badge-warning">Top 50</span>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6, maxHeight: 400, overflowY: 'auto' }}>
          {criticalNodes.slice(0, 20).map((node) => (
            <button
              key={node.node_id}
              onClick={() => {
                setSelectedNode(node.node_id)
                onSimulate?.(node.node_id)
              }}
              style={{
                display: 'flex',
                alignItems: 'center',
                background: selectedNode === node.node_id ? 'rgba(239,68,68,0.1)' : 'transparent',
                border: `1px solid ${selectedNode === node.node_id ? 'var(--color-danger)' : 'var(--border)'}`,
                borderRadius: 6,
                padding: '8px 12px',
                cursor: 'pointer',
                textAlign: 'left',
                gap: 10,
                transition: 'all 0.15s',
              }}
            >
              <div style={{
                width: 28, height: 28, borderRadius: '50%', flexShrink: 0,
                background: node.rank <= 5 ? '#ef4444' : node.rank <= 15 ? '#f59e0b' : '#22c55e',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontSize: '0.7rem', fontWeight: 700, color: '#0a1628',
              }}>
                {node.rank}
              </div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-primary)', fontFamily: 'var(--font-mono)' }}>
                  {node.lat.toFixed(4)}, {node.lon.toFixed(4)}
                </div>
                <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                  Score: {node.criticality_score.toFixed(4)} · Flood: {(node.flood_risk_score * 100).toFixed(0)}%
                </div>
              </div>
              <ChevronRight size={14} color="var(--text-muted)" />
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

function ResultMetric({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ background: 'rgba(0,0,0,0.2)', borderRadius: 6, padding: '8px 10px' }}>
      <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginBottom: 2 }}>{label}</div>
      <div style={{ fontSize: '1rem', fontWeight: 700, color }}>{value}</div>
    </div>
  )
}
