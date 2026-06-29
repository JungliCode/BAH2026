import React from 'react';
import { AlertTriangle, Activity } from 'lucide-react';
import { useAppStore } from '@/store/appStore';
import { useGatekeeperNodes, useSimulateNode } from '@/api/analysis.api';
import './Sidebar.css';

interface Props {
  activeTab: string;
  onChange: (tab: string) => void;
}

export default function Sidebar({ activeTab, onChange }: Props) {
  const setTargetLocation = useAppStore(s => s.setTargetLocation);
  const simulationResult = useAppStore(s => s.simulationResult);
  const setSimulationResult = useAppStore(s => s.setSimulationResult);
  const extractionStatus = useAppStore(s => s.extractionStatus);
  const ablationMode = useAppStore(s => s.ablationMode);
  const setAblationMode = useAppStore(s => s.setAblationMode);
  const setAblationNode = useAppStore(s => s.setAblationNode);
  const analyzeBbox = useAppStore(s => s.analyzeBbox);
  const routingMode = useAppStore(s => s.routingMode);
  const setRoutingMode = useAppStore(s => s.setRoutingMode);
  const routingOrigin = useAppStore(s => s.routingOrigin);
  const routingDest = useAppStore(s => s.routingDest);
  const [lat, setLat] = React.useState('12.9716');
  const [lng, setLng] = React.useState('77.5946');

  const { data: gatekeeperData } = useGatekeeperNodes(5, analyzeBbox, extractionStatus === 'success');
  const simulateNodeMutation = useSimulateNode();

  const handleNavigate = (e: React.FormEvent) => {
    e.preventDefault();
    const parsedLat = parseFloat(lat);
    const parsedLng = parseFloat(lng);
    if (!isNaN(parsedLat) && !isNaN(parsedLng)) {
      setTargetLocation([parsedLat, parsedLng]);
    }
  };

  const handleStressTest = () => {
    if (!gatekeeperData?.nodes?.length) return;
    setAblationMode(true);
    // Pan to the most critical node to bring targets into view
    const mostCritical = gatekeeperData.nodes[0];
    setTargetLocation([mostCritical.lat, mostCritical.lon]);
  };

  const handleReset = () => {
    setSimulationResult(null);
    setAblationMode(false);
    setAblationNode(null);
    setRoutingMode(false);
  };

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <img src="https://upload.wikimedia.org/wikipedia/commons/b/bd/Indian_Space_Research_Organisation_Logo.svg" alt="ISRO Logo" />
      </div>
      
      <div className="sidebar-section" style={{ padding: '16px', flex: 1 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
          <Activity size={16} color="var(--brand-blue)" />
          <h3 style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600, margin: 0 }}>Network Stress Test</h3>
        </div>

        <div style={{ background: 'var(--bg-inset)', padding: '12px', borderRadius: '8px', marginBottom: '12px' }}>
          <div style={{ fontSize: '10px', color: 'var(--text-muted)', marginBottom: '4px' }}>Topological Bottlenecks</div>
          <div style={{ fontSize: '14px', fontWeight: 700, color: extractionStatus === 'success' ? 'var(--text-primary)' : 'var(--text-muted)' }}>
            {extractionStatus === 'success' ? `Top ${gatekeeperData?.nodes?.length || 0} Critical Nodes Identified` : 'Pending Viewport Analysis...'}
          </div>
          <div style={{ fontSize: '10px', color: 'var(--text-secondary)', marginTop: '4px' }}>Based on Betweenness Centrality</div>
        </div>

        {!simulationResult ? (
          <button 
            onClick={handleStressTest}
            disabled={ablationMode || extractionStatus !== 'success' || !gatekeeperData?.nodes?.length}
            style={{ 
              width: '100%', padding: '10px', background: ablationMode ? 'var(--bg-void)' : (extractionStatus !== 'success' ? 'var(--bg-void)' : 'rgba(239, 68, 68, 0.1)'), 
              color: ablationMode ? 'var(--text-muted)' : (extractionStatus !== 'success' ? 'var(--text-muted)' : 'var(--red)'), 
              border: ablationMode ? '1px solid var(--border-panel)' : (extractionStatus !== 'success' ? '1px solid var(--border-panel)' : '1px solid rgba(239, 68, 68, 0.3)'), 
              borderRadius: '6px', fontWeight: 600, fontSize: '12px', cursor: (ablationMode || extractionStatus !== 'success') ? 'not-allowed' : 'pointer',
              display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '8px', transition: 'all 0.2s'
            }}>
            {ablationMode ? 'Select Target on Map...' : (
              <><AlertTriangle size={14} /> Initiate Node Ablation Mode</>
            )}
          </button>
        ) : (
          <div style={{ background: 'var(--bg-inset)', padding: '12px', borderRadius: '8px', border: '1px solid var(--red)' }}>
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
              {simulationResult.disconnected_nodes?.length > 0 ? ` ${simulationResult.disconnected_nodes.length} nodes became fully disconnected.` : ' Network remains contiguous but degraded.'}
            </div>

            <button onClick={handleReset} style={{ width: '100%', marginTop: '12px', padding: '6px', background: 'var(--bg-void)', border: '1px solid var(--border-panel)', color: 'var(--text-primary)', borderRadius: '4px', fontSize: '11px', cursor: 'pointer', fontWeight: 600 }}>
              Reset Simulation
            </button>
          </div>
        )}
        
        {/* Routing Tools */}
        <div style={{ marginTop: '16px', background: 'var(--bg-inset)', padding: '12px', borderRadius: '8px' }}>
          <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '8px', fontWeight: 600 }}>Emergency Routing</div>
          
          <button 
            onClick={() => setRoutingMode(!routingMode)}
            style={{ 
              width: '100%', padding: '10px', background: routingMode ? 'var(--bg-void)' : 'rgba(14, 165, 233, 0.1)', 
              color: routingMode ? 'var(--text-muted)' : 'var(--brand-blue)', 
              border: routingMode ? '1px solid var(--border-panel)' : '1px solid rgba(14, 165, 233, 0.3)', 
              borderRadius: '6px', fontWeight: 600, fontSize: '12px', cursor: 'pointer',
              marginBottom: '8px'
            }}>
            {routingMode ? 'Cancel Routing' : 'Find Shortest Path'}
          </button>
          
          {routingMode && (
            <div style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>
              <div style={{ marginBottom: '4px' }}>
                <span style={{ color: routingOrigin ? 'var(--green)' : 'var(--text-muted)' }}>●</span> Origin: {routingOrigin ? `Selected (${routingOrigin.node_id.substring(0,8)})` : 'Click on map...'}
              </div>
              <div>
                <span style={{ color: routingDest ? 'var(--brand-blue)' : 'var(--text-muted)' }}>●</span> Dest: {routingDest ? `Selected (${routingDest.node_id.substring(0,8)})` : (routingOrigin ? 'Click on map...' : 'Waiting for Origin...')}
              </div>
            </div>
          )}
        </div>
        
      </div>

      <div className="sidebar-section" style={{ padding: '24px 16px', marginTop: 'auto', borderTop: '1px solid var(--border-panel)' }}>
        <h3 style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '12px', fontWeight: 600 }}>Map Navigation</h3>
        <form onSubmit={handleNavigate} style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          <div style={{ display: 'flex', gap: '8px' }}>
            <div style={{ flex: 1 }}>
              <label style={{ fontSize: '10px', color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Latitude</label>
              <input 
                type="text" 
                value={lat} 
                onChange={e => setLat(e.target.value)}
                style={{ width: '100%', background: 'var(--bg-inset)', border: '1px solid var(--border-panel)', padding: '6px', borderRadius: '4px', color: 'var(--text-primary)', fontSize: '12px' }} 
              />
            </div>
            <div style={{ flex: 1 }}>
              <label style={{ fontSize: '10px', color: 'var(--text-muted)', display: 'block', marginBottom: '4px' }}>Longitude</label>
              <input 
                type="text" 
                value={lng} 
                onChange={e => setLng(e.target.value)}
                style={{ width: '100%', background: 'var(--bg-inset)', border: '1px solid var(--border-panel)', padding: '6px', borderRadius: '4px', color: 'var(--text-primary)', fontSize: '12px' }} 
              />
            </div>
          </div>
          <button type="submit" style={{ background: 'var(--brand-blue)', color: 'white', border: 'none', padding: '8px', borderRadius: '4px', fontSize: '12px', fontWeight: 600, cursor: 'pointer', marginTop: '4px' }}>
            Go to Location
          </button>
        </form>
      </div>

    </aside>
  );
}
