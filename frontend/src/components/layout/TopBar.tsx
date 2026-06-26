// components/layout/TopBar.tsx
// ==============================
// Fixed top bar: ISRO badge, title, live status indicator, coordinates.
// Fully reactive to WebSocket connection state from the Zustand store.

import React, { useState, useEffect } from 'react'
import './TopBar.css'
import { useAppStore } from '@/store/appStore'

export default function TopBar() {
  const wsConnected = useAppStore((s) => s.wsConnected)
  const [time, setTime] = useState(getIST())

  useEffect(() => {
    const id = setInterval(() => setTime(getIST()), 1000)
    return () => clearInterval(id)
  }, [])

  return (
    <header className="topbar" role="banner">
      <div className="topbar-left">
        <div className="logo-badge" aria-label="ISRO NRSC">ISRO · NRSC</div>
        <div>
          <span className="topbar-title">Route Resilience Intelligence Platform</span>
          <span className="topbar-sub">
            Bengaluru Urban Mobility · Bhartiya Antariksh Hackathon 2026
          </span>
        </div>
      </div>

      <div className="topbar-right">
        <div
          className={`status-dot ${wsConnected ? '' : 'offline'}`}
          title={wsConnected ? 'Live WebSocket connected' : 'Disconnected'}
        />
        <span className="status-txt">
          {wsConnected ? 'Live analysis · Cartosat-3 + Sentinel-2' : 'Connecting…'}
        </span>
        <div className="coord-badge" aria-label="Bengaluru coordinates">
          12.9716° N&nbsp;&nbsp;77.5946° E
        </div>
        <span className="topbar-time" aria-label="Current IST time">{time} IST</span>
      </div>
    </header>
  )
}

function getIST(): string {
  return new Date().toLocaleTimeString('en-IN', {
    timeZone: 'Asia/Kolkata',
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })
}
