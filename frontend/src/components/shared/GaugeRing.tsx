// components/shared/GaugeRing.tsx
import React from 'react'
import './shared.css'

interface StatEntry { val: string; label: string }
interface Props { score: number; max?: number; color?: string; stats?: StatEntry[] }

export default function GaugeRing({ score, max = 100, color = 'var(--green)', stats = [] }: Props) {
  const r = 40
  const circ = 2 * Math.PI * r
  const offset = circ - (circ * (score / max))

  return (
    <div>
      <div className="gauge-wrap">
        <svg width="100" height="100" viewBox="0 0 100 100">
          <circle cx="50" cy="50" r={r} fill="none" stroke="var(--border-panel)" strokeWidth="8" />
          <circle
            cx="50" cy="50" r={r} fill="none"
            stroke={color} strokeWidth="8"
            strokeDasharray={circ}
            strokeDashoffset={offset}
            strokeLinecap="round"
            transform="rotate(-90 50 50)"
            style={{ transition: 'stroke-dashoffset 0.8s ease-out' }}
          />
          <text x="50" y="46" textAnchor="middle" fill="var(--text-primary)" fontSize="18" fontWeight="600">
            {Math.round(score)}
          </text>
          <text x="50" y="60" textAnchor="middle" fill="var(--text-dim)" fontSize="9">/{max}</text>
        </svg>
      </div>
      {stats.length > 0 && (
        <div className="gauge-stats">
          {stats.map((s) => (
            <div className="gauge-stat" key={s.label}>
              <div className="gauge-stat-val">{s.val}</div>
              <div className="gauge-stat-lbl">{s.label}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
