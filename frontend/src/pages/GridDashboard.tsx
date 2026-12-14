import React, { useEffect, useRef } from 'react';
import './GridDashboard.css';

import MapCanvas from '@/components/tabs/map/MapCanvas';
import TourGuide from '@/components/TourGuide';
import { useAppStore } from '@/store/appStore';
import { useResilienceReport, useGatekeeperNodes, useEvaluationMetrics } from '@/api/analysis.api';
import { AlertTriangle, Activity } from 'lucide-react';

export default function GridDashboard() {
  const extractionStatus = useAppStore(s => s.extractionStatus);
  const extractionLogs = useAppStore(s => s.extractionLogs);

  const analyzeBbox = useAppStore(s => s.analyzeBbox);
  const setTargetLocation = useAppStore(s => s.setTargetLocation);
  
  const ablationMode = useAppStore(s => s.ablationMode);
  const setAblationMode = useAppStore(s => s.setAblationMode);
  const simulationResult = useAppStore(s => s.simulationResult);
  const setSimulationResult = useAppStore(s => s.setSimulationResult);
  const setAblationNode = useAppStore(s => s.setAblationNode);
  const setRoutingMode = useAppStore(s => s.setRoutingMode);

  const handleStressTest = () => {
    if (!gatekeeperData?.nodes?.length) return;
    setAblationMode(true);
    const mostCritical = gatekeeperData.nodes[0];
    setTargetLocation([mostCritical.lat, mostCritical.lon]);
  };

  const handleReset = () => {
    setSimulationResult(null);
    setAblationMode(false);
    setAblationNode(null);
    setRoutingMode(false);
  };
  
  const { data: resilience } = useResilienceReport('default', extractionStatus === 'success');
  const { data: gatekeeperData } = useGatekeeperNodes(10, analyzeBbox, extractionStatus === 'success');
  const { data: evalMetrics, isFetching: evalLoading } = useEvaluationMetrics(
    analyzeBbox,
    extractionStatus === 'success',
  );

  const logsEndRef = useRef<HTMLDivElement>(null);
  
  useEffect(() => {
    if (logsEndRef.current) {
      logsEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [extractionLogs, extractionStatus]);

  const routingOrigin = useAppStore(s => s.routingOrigin);
  const routingDest = useAppStore(s => s.routingDest);
  const routingMode = useAppStore(s => s.routingMode);
  const targetLocation = useAppStore(s => s.targetLocation);
  
  const [lat, setLat] = React.useState('');
  const [lng, setLng] = React.useState('');

  useEffect(() => {
    if (targetLocation) {
      setLat(targetLocation[0].toFixed(5));
      setLng(targetLocation[1].toFixed(5));
    }
  }, [targetLocation]);

  const handleNavigate = (e: React.FormEvent) => {
    e.preventDefault();
    if (targetLocation) {
      setTargetLocation(null);
    } else {
      const parsedLat = parseFloat(lat);
      const parsedLng = parseFloat(lng);
      if (!isNaN(parsedLat) && !isNaN(parsedLng)) {
        setTargetLocation([parsedLat, parsedLng]);
      }
    }
  };

  return (
    <div className="grid-dashboard">
      <TourGuide />
      <div className="grid-main">
        {/* Left Column (Tools & Metrics) */}
        <div className="grid-left" style={{ overflowY: 'auto', paddingRight: '4px' }}>
          {/* Routing Tools */}
          <div id="tour-emergency-routing" className="widget-card" style={{ padding: '12px' }}>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '12px', fontWeight: 600 }}>Emergency Routing</div>
            
            <button 
              onClick={() => setRoutingMode(!routingMode)}
              style={{ 
                width: '100%', padding: '10px', background: routingMode ? 'rgba(239, 68, 68, 0.1)' : 'rgba(14, 165, 233, 0.1)', 
                color: routingMode ? 'var(--red)' : 'var(--brand-blue)', 
                border: routingMode ? '1px solid rgba(239, 68, 68, 0.3)' : '1px solid rgba(14, 165, 233, 0.3)', 
                borderRadius: '6px', fontWeight: 600, fontSize: '12px', cursor: 'pointer',
                marginBottom: '12px'
              }}>
              {routingMode ? 'Cancel Routing' : 'Find Shortest Path'}
            </button>
            
            {routingMode && (
              <div style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>
                <div style={{ marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <span style={{ color: routingOrigin ? 'var(--green)' : 'var(--text-muted)' }}>●</span> 
                  Origin: {routingOrigin ? `Selected (${routingOrigin.node_id.substring(0,8)})` : 'Click on map...'}
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <span style={{ color: routingDest ? 'var(--brand-blue)' : 'var(--text-muted)' }}>●</span> 
                  Dest: {routingDest ? `Selected (${routingDest.node_id.substring(0,8)})` : (routingOrigin ? 'Click on map...' : 'Waiting for Origin...')}
                </div>
              </div>
            )}
          </div>

          {/* Map Navigation */}
          <div id="tour-map-navigation" className="widget-card" style={{ padding: '12px' }}>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '10px', fontWeight: 600 }}>Map Navigation</div>
            <form onSubmit={handleNavigate} style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <div style={{ display: 'flex', gap: '12px' }}>
                <div style={{ flex: 1 }}>
                  <label style={{ fontSize: '10px', color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>Latitude</label>
                  <input 
                    type="text" 
                    value={lat} 
                    onChange={e => setLat(e.target.value)}
                    style={{ width: '100%', background: 'var(--bg-inset)', border: '1px solid var(--border-panel)', padding: '8px', borderRadius: '4px', color: 'var(--text-primary)', fontSize: '12px' }} 
                  />
                </div>
                <div style={{ flex: 1 }}>
                  <label style={{ fontSize: '10px', color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>Longitude</label>
                  <input 
                    type="text" 
                    value={lng} 
                    onChange={e => setLng(e.target.value)}
                    style={{ width: '100%', background: 'var(--bg-inset)', border: '1px solid var(--border-panel)', padding: '8px', borderRadius: '4px', color: 'var(--text-primary)', fontSize: '12px' }} 
                  />
                </div>
              </div>
              <button 
                type="submit" 
                style={{ 
                  background: targetLocation ? 'rgba(239, 68, 68, 0.1)' : 'var(--brand-blue)', 
                  color: targetLocation ? 'var(--red)' : 'white', 
                  border: targetLocation ? '1px solid rgba(239, 68, 68, 0.3)' : 'none', 
                  padding: '10px', 
                  borderRadius: '4px', 
                  fontSize: '12px', 
                  fontWeight: 600, 
                  cursor: 'pointer', 
                  marginTop: '4px' 
                }}
              >
                {targetLocation ? 'Remove Coordinates' : 'Go to Coordinates'}
              </button>
            </form>
          </div>

          {/* Network Resilience Index Panel */}
          <div id="tour-resilience-index" className="widget-card" style={{ padding: '12px' }}>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '10px', fontWeight: 600 }}>Network Resilience Index</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>Fiedler Eigenvalue</span>
                <span style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--brand-blue)' }}>
                  {extractionStatus === 'success'
                    ? (resilience?.n_components && resilience.n_components > 1 && resilience.lcc_fiedler_value !== undefined
                        ? `${resilience.fiedler_value.toFixed(4)} (LCC ${resilience.lcc_fiedler_value.toFixed(4)})`
                        : (resilience?.fiedler_value.toFixed(4) || '---'))
                    : '---'}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>Global Efficiency</span>
                <span style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--text-primary)' }}>
                  {extractionStatus === 'success' ? ((resilience?.global_efficiency || 0).toFixed(3)) : '---'}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>Connectivity Ratio</span>
                <span style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--green)' }}>
                  {extractionStatus === 'success' ? `${((resilience?.connectivity_ratio || 0) * 100).toFixed(1)}%` : '---'}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderTop: '1px solid var(--border-panel)', paddingTop: '8px', marginTop: '2px' }}>
                <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>Total Nodes / Edges</span>
                <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>
                  {extractionStatus === 'success' ? `${resilience?.n_nodes || 0} / ${resilience?.n_edges || 0}` : '--- / ---'}
                </span>
              </div>
            </div>
          </div>

          {/* Core Technical Metrics */}
          <div id="tour-eval-metrics" className="widget-card" style={{ padding: '12px' }}>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '10px', fontWeight: 600 }}>Core Technical Metrics</div>
            {extractionStatus !== 'success' ? (
              <div style={{ fontSize: '10px', color: 'var(--text-muted)', textAlign: 'center', padding: '8px 0' }}>Run extraction to compute real metrics vs OSM</div>
            ) : evalLoading ? (
              <div style={{ fontSize: '10px', color: 'var(--brand-blue)', textAlign: 'center', padding: '8px 0' }}>⏳ Comparing with OSM ground truth...</div>
            ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }} title="Spatial 15m buffer IoU / Dice vs OSM">IoU & Dice Score</span>
                <span style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--text-primary)' }}>
                  {evalMetrics ? `${evalMetrics.iou}% / ${evalMetrics.dice}%` : '---'}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }} title="Relaxed 22.5m spatial buffer IoU vs OSM">Length-Complete (rIoU)</span>
                <span style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--text-primary)' }}>
                  {evalMetrics ? `${evalMetrics.r_iou}%` : '---'}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>Generalisation</span>
                <span style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--text-primary)' }}>
                  {evalMetrics?.generalisation || '---'}
                </span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }} title="Average Path Length Similarity (APLS) across matched O-D pairs vs OSM">Topological Accuracy (APLS)</span>
                <span style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--green)' }}>
                  {evalMetrics ? `${evalMetrics.topological_accuracy}%` : '---'}
                </span>
              </div>
            </div>
            )}
          </div>

        </div>

        {/* Center Map */}
        <div className="grid-center">
          <div id="tour-world-map" className="widget-card map-widget">
            <div className="widget-header">World Map</div>
            <div className="map-container-inner" style={{ display: 'flex', flexDirection: 'column', position: 'relative', flex: 1 }}>
               <MapCanvas />
            </div>
          </div>
        </div>

        {/* Right Column */}
        <div className="grid-right">
          
          <div id="tour-realtime-logs" className="widget-card" style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
            <div className="widget-header">REAL-TIME PROCESSING LOGS</div>
            <div className="widget-content" style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <div style={{ padding: '8px', background: 'var(--bg-inset)', borderRadius: '4px', fontFamily: 'monospace', fontSize: '11px', color: 'var(--text-secondary)' }}>
                Status: <span style={{ color: extractionStatus === 'running' ? 'var(--brand-blue)' : extractionStatus === 'success' ? 'var(--green)' : extractionStatus === 'error' ? 'var(--red)' : 'var(--text-muted)', fontWeight: 'bold' }}>{extractionStatus.toUpperCase()}</span>
              </div>
              
              <div style={{ flex: 1, background: 'var(--bg-void)', borderRadius: '4px', border: '1px solid var(--border-panel)', padding: '12px', overflowY: 'auto', fontFamily: 'monospace', fontSize: '11px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {extractionLogs.length === 0 && extractionStatus === 'idle' && (
                  <div style={{ color: 'var(--text-muted)' }}>Zoom into a region and click 'Analyze Viewport' to begin real-time extraction...</div>
                )}
                
                {extractionLogs.map((log, i) => (
                  <div key={i} style={{ color: log.includes('ERROR') ? 'var(--red)' : log.includes('SUCCESS') ? 'var(--green)' : log.includes('Wait') ? 'var(--yellow)' : 'var(--text-secondary)' }}>
                    <span style={{ color: '#6b7280' }}>[{new Date().toLocaleTimeString()}]</span> {log}
                  </div>
                ))}

                {extractionStatus === 'running' && (
                  <div style={{ color: 'var(--brand-blue)', animation: 'pulse 1.5s infinite' }}>
                    _
                  </div>
                )}
                <div ref={logsEndRef} />
              </div>
            </div>
          </div>

          <div className="widget-card" style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
            <div className="widget-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span>NETWORK STRESS TEST & RANKINGS</span>
              <Activity size={14} color="var(--brand-blue)" />
            </div>
            
            <div className="widget-content" style={{ flex: 1, overflowY: 'auto', paddingRight: '4px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
              
              {!simulationResult ? (
                <button 
                  id="tour-stress-test"
                  onClick={handleStressTest}
                  disabled={ablationMode || extractionStatus !== 'success' || !gatekeeperData?.nodes?.length}
                  style={{ 
                    width: '100%', padding: '10px', background: ablationMode ? 'var(--bg-void)' : (extractionStatus !== 'success' ? 'var(--bg-void)' : 'rgba(239, 68, 68, 0.1)'), 
                    color: ablationMode ? 'var(--text-muted)' : (extractionStatus !== 'success' ? 'var(--text-muted)' : 'var(--red)'), 
                    border: ablationMode ? '1px solid var(--border-panel)' : (extractionStatus !== 'success' ? '1px solid var(--border-panel)' : '1px solid rgba(239, 68, 68, 0.3)'), 
                    borderRadius: '6px', fontWeight: 600, fontSize: '12px', cursor: (ablationMode || extractionStatus !== 'success') ? 'not-allowed' : 'pointer',
                    display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '8px', transition: 'all 0.2s', flexShrink: 0
                  }}>
                  {ablationMode ? 'Select a Gatekeeper Node on Map...' : (
                    <><AlertTriangle size={14} /> Run Stress Test (Node Ablation)</>
                  )}
                </button>
              ) : (
                <div style={{ background: 'var(--bg-inset)', padding: '12px', borderRadius: '8px', border: '1px solid var(--red)', flexShrink: 0 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--red)', marginBottom: '12px', fontWeight: 600, fontSize: '12px' }}>
                    <AlertTriangle size={14} /> Node Ablation Active
                  </div>
                  
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                    <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Baseline Connectivity (Components)</span>
                    <span style={{ fontSize: '11px', color: 'var(--text-primary)', fontWeight: 600 }}>{simulationResult.n_components_before}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                    <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Post-Ablation Components</span>
                    <span style={{ fontSize: '11px', color: 'var(--red)', fontWeight: 700 }}>{simulationResult.n_components_after}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '12px' }}>
                    <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Fiedler Eigenvalue Drop</span>
                    <span style={{ fontSize: '11px', color: 'var(--red)', fontWeight: 700 }}>{(simulationResult.fiedler_drop * 100).toFixed(2)}%</span>
                  </div>

                  <div style={{ height: '4px', background: 'var(--bg-void)', borderRadius: '2px', overflow: 'hidden', marginBottom: '8px' }}>
                    <div style={{ width: `${Math.min(100, Math.max(10, simulationResult.path_length_increase_pct))}%`, height: '100%', background: 'var(--red)' }} />
                  </div>
                  <div style={{ fontSize: '10px', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                    Path lengths increased by {simulationResult.path_length_increase_pct.toFixed(1)}%. 
                    {simulationResult.disconnected_nodes?.length > 0 ? ` ${simulationResult.disconnected_nodes.length} nodes fully disconnected.` : ' Network remains contiguous.'}
                  </div>

                  <button onClick={handleReset} style={{ width: '100%', marginTop: '12px', padding: '6px', background: 'var(--bg-void)', border: '1px solid var(--border-panel)', color: 'var(--text-primary)', borderRadius: '4px', fontSize: '11px', cursor: 'pointer', fontWeight: 600 }}>
                    Reset Simulation
                  </button>
                </div>
              )}

              <div id="tour-rankings" style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginBottom: '4px' }}>Top 10 Critical Nodes Identified</div>
                {!gatekeeperData?.nodes?.length ? (
                  <div style={{ color: 'var(--text-muted)', fontSize: '11px', padding: '12px', textAlign: 'center' }}>
                    Awaiting viewport analysis...
                  </div>
                ) : (
                  gatekeeperData.nodes.map((node, i) => (
                    <div 
                      key={node.node_id} 
                      style={{ background: 'var(--bg-inset)', padding: '10px', borderRadius: '6px', borderLeft: i < 3 ? '3px solid var(--red)' : '3px solid var(--border-panel)', cursor: 'pointer', transition: 'background 0.2s' }}
                      onClick={() => setTargetLocation([node.lat, node.lon])}
                      onMouseOver={e => e.currentTarget.style.background = 'var(--bg-card)'}
                      onMouseOut={e => e.currentTarget.style.background = 'var(--bg-inset)'}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                        <span style={{ fontSize: '12px', fontWeight: 'bold', color: 'var(--text-primary)' }}>Rank #{node.rank}</span>
                        <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>ID: {node.node_id.substring(0,8)}...</span>
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px' }}>
                        <span style={{ color: 'var(--text-secondary)' }}>Centrality: <span style={{ color: 'var(--red)', fontWeight: 'bold' }}>{node.betweenness.toFixed(3)}</span></span>
                      </div>
                    </div>
                  ))
                )}
              </div>

            </div>
          </div>

        </div>
      </div>



    </div>
  );
}
