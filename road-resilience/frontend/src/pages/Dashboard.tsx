// frontend/src/pages/Dashboard.tsx
// ==================================
// Main dashboard page — stitches together map, metrics, and sidebar.

import React, { useEffect } from 'react'
import { useAppStore } from '@/store/appStore'
import { useWebSocket } from '@/hooks/useWebSocket'
import { useResilienceReport, useGatekeeper, useGraphStats } from '@/api/client'
import MapView from '@/components/map/MapView'
import MetricsPanel from '@/components/charts/MetricsPanel'
import SimulationPanel from '@/components/simulation/SimulationPanel'
import AlertBanner from '@/components/ui/AlertBanner'
import { Activity, Wifi, WifiOff } from 'lucide-react'

export default function Dashboard() {
  const { simulateNode } = useWebSocket()
  const wsConnected = useAppStore((s) => s.wsConnected)
  const alerts = useAppStore((s) => s.alerts)
  const setResilienceReport = useAppStore((s) => s.setResilienceReport)
  const setCriticalNodes = useAppStore((s) => s.setCriticalNodes)
  const setGraphStats = useAppStore((s) => s.setGraphStats)

  const { data: resilience } = useResilienceReport()
  const { data: gatekeeper } = useGatekeeper(50)
  const { data: stats } = useGraphStats()

  // Sync API data into store
  useEffect(() => { if (resilience) setResilienceReport(resilience) }, [resilience])
  useEffect(() => { if (gatekeeper?.nodes) setCriticalNodes(gatekeeper.nodes) }, [gatekeeper])
  useEffect(() => { if (stats) setGraphStats(stats) }, [stats])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', gap: 16 }}>
      {/* Header status bar */}
      <div className="header">
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <Activity size={20} color="var(--color-primary)" />
          <h1 style={{ fontSize: '1rem', fontWeight: 600 }}>
            Road Resilience — Bengaluru
          </h1>
          <span className="badge badge-info">ISRO BAH 2026</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          {wsConnected
            ? <><Wifi size={14} color="var(--color-success)" /><span style={{ fontSize: '0.75rem', color: 'var(--color-success)' }}>Live</span></>
            : <><WifiOff size={14} color="var(--color-danger)" /><span style={{ fontSize: '0.75rem', color: 'var(--color-danger)' }}>Offline</span></>
          }
        </div>
      </div>

      {/* Alert banners */}
      <div style={{ padding: '0 24px' }}>
        {alerts.filter(a => a.severity === 'critical').slice(0, 2).map(alert => (
          <AlertBanner key={alert.id} alert={alert} />
        ))}
      </div>

      {/* Main grid */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: '1fr 380px',
        gap: 16,
        padding: '0 24px 24px',
        flex: 1,
        minHeight: 0,
      }}>
        {/* Left — Map */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <MetricsPanel />
          <MapView onNodeClick={simulateNode} style={{ flex: 1 }} />
        </div>

        {/* Right — Simulation + Gatekeeper */}
        <SimulationPanel />
      </div>
    </div>
  )
}
