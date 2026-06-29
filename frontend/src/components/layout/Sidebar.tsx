import React from 'react';
import { AlertTriangle, Activity } from 'lucide-react';
import { useAppStore } from '@/store/appStore';
import { useGatekeeperNodes, useSimulateNode, useResilienceReport } from '@/api/analysis.api';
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
  const { data: resilience } = useResilienceReport();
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

        {/* Network Resilience Index Panel */}
        <div style={{ marginTop: '16px', background: 'var(--bg-inset)', padding: '12px', borderRadius: '8px' }}>
          <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '8px', fontWeight: 600 }}>Network Resilience Index</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>Fiedler Eigenvalue</span>
              <span style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--brand-blue)' }}>
                {resilience?.fiedler_value.toFixed(4) || '---'}
              </span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>Global Efficiency</span>
              <span style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--text-primary)' }}>
                {(resilience?.global_efficiency || 0).toFixed(3)}
              </span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>Connectivity Ratio</span>
              <span style={{ fontSize: '11px', fontWeight: 'bold', color: 'var(--green)' }}>
                {((resilience?.connectivity_ratio || 0) * 100).toFixed(1)}%
              </span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderTop: '1px solid var(--border-panel)', paddingTop: '6px', marginTop: '2px' }}>
              <span style={{ fontSize: '10px', color: 'var(--text-secondary)' }}>Total Nodes / Edges</span>
              <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>
                {resilience?.n_nodes || 0} / {resilience?.n_edges || 0}
              </span>
            </div>
          </div>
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
