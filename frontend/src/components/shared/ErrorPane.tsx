// components/shared/ErrorPane.tsx
import React from 'react'
import './shared.css'
export default function ErrorPane({ text = 'API unavailable — showing cached data' }: { text?: string }) {
  return <div className="error-pane"><div>⚠ {text}</div></div>
}
