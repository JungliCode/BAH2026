import React from 'react';
import './GridDashboard.css';

import MapCanvas from '@/components/tabs/map/MapCanvas';
import { useAppStore } from '@/store/appStore';

export default function GridDashboard() {
  const extractionStatus = useAppStore(s => s.extractionStatus);
  const extractionLogs = useAppStore(s => s.extractionLogs);

  return (
    <div className="grid-dashboard">
      <div className="grid-main">
        {/* Left Column */}


        {/* Center Map */}
        <div className="grid-center">
          <div className="widget-card map-widget">
            <div className="widget-header">World Map</div>
            <div className="map-container-inner" style={{ position: 'relative', flex: 1 }}>
               <MapCanvas />
            </div>
          </div>
        </div>

        {/* Right Column */}
        <div className="grid-right">
          <div className="widget-card" style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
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
              </div>
            </div>
          </div>
        </div>
      </div>



    </div>
  );
}
