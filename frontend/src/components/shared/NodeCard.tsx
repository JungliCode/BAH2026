// components/shared/NodeCard.tsx
import React from 'react'
import './shared.css'
import type { CriticalNode } from '@/store/appStore'

interface Props { node: CriticalNode; selected?: boolean; onClick?: () => void }

const KNOWN: Record<string, string> = {
  'silk-board': 'Silk Board Junction',
  'kr-puram': 'KR Puram Bridge',
  'hebbal': 'Hebbal Flyover',
  'marathahalli': 'Marathahalli',
  'bellary': 'Bellary Road',
}

export default function NodeCard({ node, selected, onClick }: Props) {
  const name = node.name ?? KNOWN[node.node_id] ?? `Node ${node.node_id.slice(0, 8)}`
  const bc = node.betweenness
  const level = bc > 0.88 ? 'crit' : bc > 0.68 ? 'high' : bc > 0.48 ? 'med' : 'low'
  const badgeLabel = level === 'crit' ? 'CRITICAL' : level === 'high' ? 'HIGH' : level === 'med' ? 'MEDIUM' : 'LOW'

  return (
    <div className={`node-card ${level} ${selected ? 'selected' : ''}`} onClick={onClick}>
      <div className="node-header">
        <div className="node-name">{name}</div>
        <span className={`badge badge-${level}`}>{badgeLabel}</span>
      </div>
      <div className="node-sub">Rank #{node.rank} · Betweenness: {bc.toFixed(3)}</div>
      <div className="node-metrics">
        <div className="node-metric">
          <div className="node-metric-val" style={{ color: level === 'crit' ? 'var(--red)' : 'var(--orange-text)' }}>
            +{(bc * 360).toFixed(0)}%
          </div>
          <div className="node-metric-lbl">Detour if removed</div>
        </div>
        <div className="node-metric">
          <div className="node-metric-val">{(node.flood_risk_score * 100).toFixed(0)}%</div>
          <div className="node-metric-lbl">Flood risk</div>
        </div>
        <div className="node-metric">
          <div className="node-metric-val">{node.degree ?? Math.floor(bc * 10)}</div>
          <div className="node-metric-lbl">Degree</div>
        </div>
      </div>
    </div>
  )
}
