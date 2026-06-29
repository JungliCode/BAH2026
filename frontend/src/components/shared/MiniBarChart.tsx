// components/shared/MiniBarChart.tsx
import React from 'react'
import './shared.css'

interface Bar { name: string; score: number; color: string }
interface Props { bars: Bar[] }
export default function MiniBarChart({ bars }: Props) {
  return (
    <div>
      {bars.map((b) => (
        <div className="mini-bar-row" key={b.name}>
          <span className="mini-bar-name" title={b.name}>{b.name}</span>
          <div className="mini-bar-track">
            <div className="mini-bar-fill" style={{ width: `${b.score * 100}%`, background: b.color }} />
          </div>
          <span className="mini-bar-score">{b.score.toFixed(2)}</span>
        </div>
      ))}
    </div>
  )
}
