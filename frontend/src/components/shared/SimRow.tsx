// components/shared/SimRow.tsx
import React from 'react'
import './shared.css'
interface Props { label: string; value: string; color?: 'red' | 'grn' | 'warn' }
export default function SimRow({ label, value, color }: Props) {
  return (
    <div className="sim-row">
      <span className="sim-lbl">{label}</span>
      <span className={`sim-val ${color ?? ''}`}>{value}</span>
    </div>
  )
}
