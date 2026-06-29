// components/shared/LoadingPane.tsx
import React from 'react'
import './shared.css'
export default function LoadingPane({ text = 'Loading…' }: { text?: string }) {
  return <div className="loading-pane"><div>{text}</div></div>
}
