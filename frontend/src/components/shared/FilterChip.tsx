// components/shared/FilterChip.tsx
import React from 'react'
import './shared.css'
interface Props { label: string; active?: boolean; onClick: () => void }
export default function FilterChip({ label, active, onClick }: Props) {
  return (
    <button className={`filter-chip ${active ? 'active' : ''}`} onClick={onClick} aria-pressed={active}>
      {label}
    </button>
  )
}
