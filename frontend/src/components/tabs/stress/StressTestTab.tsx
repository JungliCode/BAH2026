// tabs/stress/StressTestTab.tsx — Full simulation lab: scenario, node select, impact viz

import React, { useState } from 'react'
import { useAppStore } from '@/store/appStore'
import { useSimulateNode, useGatekeeperNodes } from '@/api/analysis.api'
import { SimRow, GaugeRing, NodeCard, SectionLabel, LoadingPane } from '@/components/shared'
import '@/components/shared/shared.css'
import type { SimScenario } from '@/store/appStore'

const SCENARIOS: { id: SimScenario; label: string; icon: string; desc: string }[] = [
  { id: 'flood',      label: 'Flood',           icon: '🌊', desc: 'Monsoon-level flooding disables low-elevation roads' },
  { id: 'earthquake', label: 'Earthquake',       icon: '🪨', desc: 'Structural failure of bridges and flyovers' },
  { id: 'targeted',   label: 'Targeted Attack',  icon: '🎯', desc: 'Deliberate disruption of highest-BC nodes' },
]

const MOCK_NODES = [
  { node_id: 'silk-board',   name: 'Silk Board Junction', rank: 1, betweenness: 0.94, closeness: 0.72, flood_risk_score: 0.85, criticality_score: 0.91, lat: 12.92, lon: 77.62 },
  { node_id: 'kr-puram',    name: 'KR Puram Bridge',     rank: 2, betweenness: 0.81, closeness: 0.65, flood_risk_score: 0.71, criticality_score: 0.79, lat: 12.99, lon: 77.70 },
  { node_id: 'hebbal',      name: 'Hebbal Flyover',       rank: 3, betweenness: 0.76, closeness: 0.61, flood_risk_score: 0.62, criticality_score: 0.73, lat: 13.04, lon: 77.60 },
  { node_id: 'marathahalli',name: 'Marathahalli',         rank: 4, betweenness: 0.68, closeness: 0.55, flood_risk_score: 0.48, criticality_score: 0.64, lat: 12.96, lon: 77.70 },
  { node_id: 'bellary',     name: 'Bellary Road',         rank: 5, betweenness: 0.55, closeness: 0.51, flood_risk_score: 0.38, criticality_score: 0.53, lat: 13.02, lon: 77.58 },
]

export default function StressTestTab() {
  const scenario = useAppStore((s) => s.scenario)
  const setScenario = useAppStore((s) => s.setScenario)
  const selectedNode = useAppStore((s) => s.selectedNode)
  const setSelectedNode = useAppStore((s) => s.setSelectedNode)
  const simulationResult = useAppStore((s) => s.simulationResult)
  const setSimResult = useAppStore((s) => s.setSimulationResult)
  const simulating = useAppStore((s) => s.simulating)
  const setSimulating = useAppStore((s) => s.setSimulating)

  const { data: gkData } = useGatekeeperNodes()
  const simulate = useSimulateNode()

  const nodes = gkData?.nodes ?? MOCK_NODES as any[]
  const selectedNodeData = nodes.find((n: any) => n.node_id === selectedNode)

  const handleRun = () => {
    if (!selectedNode) return
    setSimulating(true)
    simulate.mutate(
      { node_id: selectedNode, scenario },
      {
        onSuccess: (r) => { setSimResult(r); setSimulating(false) },
        onError: () => {
          // fallback mock result for demo
          setSimResult({
            removed: selectedNode, remove_type: 'node', scenario,
            fiedler_drop: 0.024, fiedler_before: 0.042, fiedler_after: 0.018,
            n_components_before: 1, n_components_after: 3,
            path_length_increase_pct: 23.4,
            disconnected_nodes: new Array(312).fill('mock'),
            alt_route_found: true,
          })
          setSimulating(false)
        },
      }
    )
  }

  return (
    <div style={{ display: 'flex', flex: 1, overflow: 'hidden', minHeight: 0 }}>

      {/* ── Left: Scenario selector + Node list ── */}
      <aside style={{ background: '#0c1220', borderRight: '1px solid #1e2d4a', width: 280, flexShrink: 0, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <div style={{ flex: 1, overflowY: 'auto', padding: '12px 14px' }} className="panel-scroll">

          <SectionLabel text="Scenario" />
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginBottom: 16 }}>
            {SCENARIOS.map((s) => (
              <button key={s.id}
                onClick={() => setScenario(s.id)}
                style={{
                  background: scenario === s.id ? 'rgba(30,58,95,0.45)' : '#111827',
                  border: `1px solid ${scenario === s.id ? '#3b82f6' : '#1e2d4a'}`,
                  borderRadius: 8, padding: '8px 10px', cursor: 'pointer',
                  textAlign: 'left', transition: 'all 0.12s', color: 'inherit', fontFamily: 'inherit',
                }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 3 }}>
                  <span>{s.icon}</span>
                  <span style={{ fontSize: 12, fontWeight: 500, color: scenario === s.id ? '#60a5fa' : '#cbd5e1' }}>{s.label}</span>
                </div>
                <div style={{ fontSize: 10, color: '#4a6080', lineHeight: 1.4 }}>{s.desc}</div>
              </button>
            ))}
          </div>

          <SectionLabel text="Select target node" />
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {nodes.slice(0, 8).map((n: any) => (
              <NodeCard key={n.node_id} node={n} selected={selectedNode === n.node_id}
                onClick={() => setSelectedNode(n.node_id)} />
            ))}
          </div>
        </div>

        <div style={{ padding: '10px 14px', borderTop: '1px solid #1e2d4a' }}>
          <button className={`action-btn ${!selectedNode ? '' : ''}`}
            onClick={handleRun} disabled={!selectedNode || simulating}>
            {simulating ? '⏳ Running simulation…' : selectedNode ? `▶ Simulate ${scenario} on ${selectedNode.replace('-', ' ')}` : 'Select a node to simulate'}
          </button>
        </div>
      </aside>

      {/* ── Center: Impact visualization ── */}
      <main style={{ flex: 1, background: '#0d1117', overflow: 'auto', padding: 20, display: 'flex', flexDirection: 'column', gap: 16 }} className="panel-scroll">
        
        <div style={{ fontSize: 13, color: '#94a3b8', fontWeight: 500 }}>
          Stress Test — Network Impact Analysis
        </div>
        <div style={{ fontSize: 11, color: '#4a6080', marginTop: -10 }}>
          {scenario === 'flood' ? 'Monsoon flood scenario: low-elevation road segments disabled' :
           scenario === 'earthquake' ? 'Seismic scenario: bridge and flyover structural failure' :
           'Targeted attack: deliberate removal of highest-betweenness nodes'}
        </div>

        {/* Before/after network visualization */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          {['Before removal', 'After removal'].map((label, idx) => (
            <div key={label} style={{ background: '#0c1220', border: `1px solid ${idx === 1 && simulationResult ? '#ef4444' : '#1e2d4a'}`, borderRadius: 8, padding: '12px 14px' }}>
              <div style={{ fontSize: 11, color: '#64748b', marginBottom: 10, fontWeight: 500 }}>{label}</div>
              <svg viewBox="0 0 300 200" style={{ width: '100%', height: 160, background: '#0d1117', borderRadius: 6 }}>
                <line x1="40" y1="40" x2="260" y2="160" stroke="#1d4ed8" strokeOpacity="0.4" strokeWidth="1.5"/>
                <line x1="150" y1="15" x2="150" y2="185" stroke="#1d4ed8" strokeOpacity="0.4" strokeWidth="1.5"/>
                <line x1="15" y1="100" x2="285" y2="100" stroke="#1d4ed8" strokeOpacity="0.4" strokeWidth="1.5"/>
                {idx === 0 ? (
                  <>
                    <circle cx="150" cy="100" r="8" fill="#ef4444" fillOpacity="0.3" stroke="#ef4444" strokeWidth="1.5"/>
                    <circle cx="150" cy="100" r="4" fill="#ef4444"/>
                    <circle cx="80" cy="80" r="6" fill="#f97316" fillOpacity="0.3" stroke="#f97316" strokeWidth="1.5"/>
                    <circle cx="80" cy="80" r="3" fill="#f97316"/>
                    <circle cx="220" cy="70" r="6" fill="#f97316" fillOpacity="0.3" stroke="#f97316" strokeWidth="1.5"/>
                    <circle cx="220" cy="70" r="3" fill="#f97316"/>
                  </>
                ) : (
                  <>
                    {/* Show the removed node as X */}
                    {simulationResult && (
                      <>
                        <line x1="140" y1="90" x2="160" y2="110" stroke="#ef4444" strokeWidth="2.5"/>
                        <line x1="160" y1="90" x2="140" y2="110" stroke="#ef4444" strokeWidth="2.5"/>
                        <circle cx="80" cy="80" r="6" fill="#ef444430" stroke="#ef4444" strokeWidth="1.5"/>
                        <circle cx="80" cy="80" r="3" fill="#ef4444"/>
                        <circle cx="220" cy="70" r="6" fill="#ef444430" stroke="#ef4444" strokeWidth="1.5"/>
                        <circle cx="220" cy="70" r="3" fill="#ef4444"/>
                        {/* Detour path */}
                        <path d="M80 80 Q50 150 220 70" fill="none" stroke="#eab308" strokeWidth="2" strokeDasharray="4 3"/>
                      </>
                    )}
                    {!simulationResult && (
                      <text x="150" y="105" textAnchor="middle" fill="#3d5470" fontSize="11">Run simulation to see impact</text>
                    )}
                  </>
                )}
              </svg>
              {idx === 1 && simulationResult && (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6, marginTop: 10 }}>
                  <div style={{ background: '#0a0e1a', borderRadius: 6, padding: '6px 8px' }}>
                    <div style={{ fontSize: 16, fontWeight: 600, color: '#f87171' }}>{simulationResult.n_components_after}</div>
                    <div style={{ fontSize: 9, color: '#3d5470' }}>Components</div>
                  </div>
                  <div style={{ background: '#0a0e1a', borderRadius: 6, padding: '6px 8px' }}>
                    <div style={{ fontSize: 16, fontWeight: 600, color: '#f87171' }}>{simulationResult.disconnected_nodes.length}</div>
                    <div style={{ fontSize: 9, color: '#3d5470' }}>Isolated nodes</div>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Fiedler comparison bar */}
        {simulationResult && (
          <div style={{ background: '#0c1220', border: '1px solid #1e2d4a', borderRadius: 8, padding: '14px 16px' }}>
            <div style={{ fontSize: 11, color: '#64748b', marginBottom: 12 }}>Fiedler value drop (λ₂)</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {[
                { label: 'Before removal', val: simulationResult.fiedler_before, color: '#22c55e' },
                { label: 'After removal',  val: simulationResult.fiedler_after,  color: '#ef4444' },
              ].map((row) => (
                <div key={row.label} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <span style={{ fontSize: 10, color: '#64748b', width: 100 }}>{row.label}</span>
                  <div style={{ flex: 1, height: 8, background: '#1e2d4a', borderRadius: 4, overflow: 'hidden' }}>
                    <div style={{ width: `${(row.val / 0.1) * 100}%`, height: '100%', background: row.color, borderRadius: 4, transition: 'width 0.8s ease' }} />
                  </div>
                  <span style={{ fontSize: 11, color: row.color, fontFamily: 'monospace', width: 50 }}>{row.val.toFixed(4)}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {!simulationResult && !simulating && (
          <div style={{ background: '#0c1220', border: '1px solid #1e2d4a', borderRadius: 8, padding: 24, textAlign: 'center', color: '#4a6080', fontSize: 12 }}>
            Select a scenario and target node from the left panel, then run the simulation. Results appear here in real time.
          </div>
        )}
        {simulating && <LoadingPane text="Running simulation — computing Fiedler drop and disconnected components…" />}
      </main>

      {/* ── Right: Results panel ── */}
      <aside style={{ background: '#0c1220', borderLeft: '1px solid #1e2d4a', width: 260, flexShrink: 0, overflow: 'auto', padding: '12px 14px' }} className="panel-scroll">
        <SectionLabel text="Impact results" />

        {simulationResult ? (
          <>
            <div style={{ marginBottom: 12 }}>
              <GaugeRing
                score={Math.max(0, 100 - simulationResult.fiedler_drop * 1000)}
                color={simulationResult.fiedler_drop > 0.02 ? '#ef4444' : '#eab308'}
              />
            </div>

            <div className="sim-panel" style={{ marginBottom: 10 }}>
              <div className="sim-title">Flood scenario — {simulationResult.removed} removed</div>
              <SimRow label="Fiedler before" value={simulationResult.fiedler_before.toFixed(4)} color="grn" />
              <SimRow label="Fiedler after" value={simulationResult.fiedler_after.toFixed(4)} color="red" />
              <SimRow label="λ₂ drop" value={`-${(simulationResult.fiedler_drop * 100).toFixed(1)}%`} color="red" />
              <SimRow label="Path length ↑" value={`+${simulationResult.path_length_increase_pct.toFixed(1)}%`} color="warn" />
              <SimRow label="Components" value={`${simulationResult.n_components_before} → ${simulationResult.n_components_after}`} color={simulationResult.n_components_after > 1 ? 'red' : 'grn'} />
              <SimRow label="Isolated nodes" value={String(simulationResult.disconnected_nodes.length)} color={simulationResult.disconnected_nodes.length > 0 ? 'red' : 'grn'} />
              <SimRow label="Alt. route" value={simulationResult.alt_route_found ? 'Yes' : 'No'} color={simulationResult.alt_route_found ? 'grn' : 'red'} />
            </div>

            <button className="action-btn" style={{ marginBottom: 6 }} onClick={() => { setSimResult(null); setSelectedNode(null) }}>
              Clear & reset
            </button>
          </>
        ) : (
          <div style={{ color: '#4a6080', fontSize: 11, lineHeight: 1.5 }}>
            Simulation results will appear here after running a stress scenario. Key outputs: Fiedler drop, disconnected components, alternative route availability.
          </div>
        )}

        <div style={{ marginTop: 16 }}>
          <SectionLabel text="Quick reference" />
          <div className="sim-panel">
            <SimRow label="λ₂ drop &gt; 50%" value="Catastrophic" color="red" />
            <SimRow label="λ₂ drop 20-50%" value="Severe" color="warn" />
            <SimRow label="λ₂ drop &lt; 20%" value="Manageable" color="grn" />
            <SimRow label="Comps &gt; 1" value="Disconnected" color="red" />
          </div>
        </div>
      </aside>
    </div>
  )
}
