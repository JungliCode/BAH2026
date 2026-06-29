// components/shared/MetricCard.tsx
import React from 'react'
import './shared.css'

interface Props {
  val: string | number
  variant?: 'good' | 'warn' | 'danger' | 'blue' | 'neutral'
  label: string
  delta?: string
}
export default function MetricCard({ val, variant = 'neutral', label, delta }: Props) {
  return (
    <div className="metric-card">
      <div className={`metric-val ${variant === 'neutral' ? '' : variant}`}>{val}</div>
      <div className="metric-lbl">{label}</div>
      {delta && <div className="metric-delta">{delta}</div>}
    </div>
  )
}
