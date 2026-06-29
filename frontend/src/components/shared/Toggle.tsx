// components/shared/Toggle.tsx
import React from 'react'
import './shared.css'
interface Props { on: boolean; onChange: () => void; label?: string }
export default function Toggle({ on, onChange, label }: Props) {
  return (
    <button
      className={`toggle ${on ? 'on' : ''}`}
      onClick={onChange}
      role="switch"
      aria-checked={on}
      aria-label={label}
    />
  )
}
