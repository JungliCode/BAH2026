// components/shared/SectionLabel.tsx
import React from 'react'
import './shared.css'
export default function SectionLabel({ text }: { text: string }) {
  return <div className="section-label">{text}</div>
}
