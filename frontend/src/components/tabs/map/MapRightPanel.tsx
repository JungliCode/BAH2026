// tabs/map/MapRightPanel.tsx — Gatekeepers / Resilience / Simulate tabs

import React, { useState } from 'react'
import { useAppStore } from '@/store/appStore'
import { useGatekeeperNodes, useResilienceReport, useSimulateNode } from '@/api/analysis.api'
import { GaugeRing, NodeCard, SimRow, LoadingPane } from '@/components/shared'
import '@/components/shared/shared.css'

const MOCK_NODES = [
  { node_id: 'silk-board', name: 'Silk Board Junction', rank: 1, betweenness: 0.94, closeness: 0.72, flood_risk_score: 0.85, criticality_score: 0.91, lat: 12.9166, lon: 77.6220, degree: 8 },
  { node_id: 'kr-puram',   name: 'KR Puram Bridge',     rank: 2, betweenness: 0.81, closeness: 0.65, flood_risk_score: 0.71, criticality_score: 0.79, lat: 12.9946, lon: 77.6967, degree: 6 },
  { node_id: 'hebbal',     name: 'Hebbal Flyover',       rank: 3, betweenness: 0.76, closeness: 0.61, flood_risk_score: 0.62, criticality_score: 0.73, lat: 13.0356, lon: 77.5970, degree: 5 },
  { node_id: 'marathahalli',name:'Marathahalli',         rank: 4, betweenness: 0.68, closeness: 0.55, flood_risk_score: 0.48, criticality_score: 0.64, lat: 12.9591, lon: 77.6971, degree: 4 },
]

export default function MapRightPanel() {
  const [tab, setTab] = useState<'gatekeepers' | 'resilience' | 'simulate'>('gatekeepers')
  const selectedNode = useAppStore((s) => s.selectedNode)
  const setSelectedNode = useAppStore((s) => s.setSelectedNode)
  const simulationResult = useAppStore((s) => s.simulationResult)
  const setSimResult = useAppStore((s) => s.setSimulationResult)
  const setSimulating = useAppStore((s) => s.setSimulating)
  const simulating = useAppStore((s) => s.simulating)

  const { data: gkData, isLoading: gkLoading } = useGatekeeperNodes()
  const { data: report } = useResilienceReport()
  const simulate = useSimulateNode()

  const nodes = gkData?.nodes ?? MOCK_NODES as any[]

  const handleSimulate = () => {
    if (!selectedNode) return
    setSimulating(true)
    simulate.mutate(
      { node_id: selectedNode, scenario: 'flood' },
      {
        onSuccess: (r) => { setSimResult(r); setSimulating(false) },
        onError: () => setSimulating(false),
      }
    )
  }

  return (
    <aside style={{ background: '#0c1220', borderLeft: '1px solid #1e2d4a', width: 280, flexShrink: 0, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      <div className="rp-tabs">
        {(['gatekeepers', 'resilience', 'simulate'] as const).map((t) => (
          <button key={t} className={`rp-tab ${tab === t ? 'active' : ''}`} onClick={() => setTab(t)}>
            {t.charAt(0).toUpperCase() + t.slice(1)}
          </button>
        ))}
      </div>

      <div style={{ flex: 1, overflowY: 'auto', padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: 8 }} className="panel-scroll">
        
        {tab === 'gatekeepers' && (
          gkLoading ? <LoadingPane text="Ranking nodes…" /> :
          nodes.slice(0, 10).map((n: any) => (
            <NodeCard key={n.node_id} node={n} selected={selectedNode === n.node_id}
              onClick={() => { setSelectedNode(n.node_id); setTab('simulate') }} />
          ))
        )}

        {tab === 'resilience' && (
          <div className="resilience-gauge">
            <div className="gauge-title">Urban resilience index</div>
            <GaugeRing
              score={report ? Math.min(report.fiedler_value * 1000, 100) : 73}
              color={report?.is_healthy ? '#22c55e' : '#ef4444'}
              stats={[
                { val: report?.fiedler_value.toFixed(3) ?? '0.042', label: 'Fiedler value λ₂' },
                { val: report ? `${(report.connectivity_ratio * 100).toFixed(1)}%` : '91.2%', label: 'Connectivity ratio' },
                { val: '2.34 km', label: 'Avg path length' },
                { val: '134', label: 'MST healed gaps' },
              ]}
            />
          </div>
        )}

        {tab === 'simulate' && (
          <>
            <div style={{ fontSize: 11, color: '#64748b', lineHeight: 1.5 }}>
              {selectedNode
                ? `Selected: ${selectedNode}. Run flood scenario simulation to measure network impact.`
                : 'Click a junction on the map or select from Gatekeepers list.'}
            </div>

            {selectedNode && (
              <button className="action-btn" onClick={handleSimulate} disabled={simulating}>
                {simulating ? 'Simulating…' : '▶ Run Flood Simulation'}
              </button>
            )}

            {simulationResult && (
              <div className="sim-panel">
                <div className="sim-title">Flood scenario — {simulationResult.removed} removed</div>
                <SimRow label="Connectivity drop" value={`-${(simulationResult.fiedler_drop * 100).toFixed(1)}%`} color="red" />
                <SimRow label="Path length ↑" value={`+${simulationResult.path_length_increase_pct.toFixed(1)}%`} color="warn" />
                <SimRow label="Isolated nodes" value={String(simulationResult.disconnected_nodes.length)} color={simulationResult.disconnected_nodes.length > 0 ? 'red' : 'grn'} />
                <SimRow label="Alt. route found" value={simulationResult.alt_route_found ? 'Yes' : 'No'} color={simulationResult.alt_route_found ? 'grn' : 'red'} />
                <SimRow label="Recovery Fiedler" value={simulationResult.fiedler_after.toFixed(4)} color="red" />
              </div>
            )}

            {!simulationResult && !selectedNode && (
              <div className="sim-panel">
                <div className="sim-title">Flood scenario — Silk Board removed</div>
                <SimRow label="Connectivity drop" value="-23.4%" color="red" />
                <SimRow label="Avg detour added" value="+4.2 km" color="warn" />
                <SimRow label="Isolated nodes" value="312" color="red" />
                <SimRow label="Alt. route found" value="Yes" color="grn" />
                <SimRow label="Recovery Fiedler" value="0.018" color="red" />
              </div>
            )}
          </>
        )}
      </div>
    </aside>
  )
}
