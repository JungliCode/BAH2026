import React, { useState } from 'react';
import { Toggle } from '@/components/shared';
import { Cpu, Server, Sliders, Database, Save } from 'lucide-react';
import './SettingsTab.css';

export default function SettingsTab() {
  const [confThreshold, setConfThreshold] = useState<number>(0.45);
  const [healingLimit, setHealingLimit] = useState<number>(50);
  const [apiUrl, setApiUrl] = useState<string>('http://localhost:8000');
  const [wsUrl, setWsUrl] = useState<string>('ws://localhost:8000/ws');
  const [autoRec, setAutoRec] = useState<boolean>(true);
  const [cacheEnabled, setCacheEnabled] = useState<boolean>(true);

  return (
    <div className="settings-tab">
      <div className="tab-header">
        <div>
          <h1>System Settings</h1>
          <p>Configure model inference thresholds, API endpoints, and system diagnostics.</p>
        </div>
      </div>

      <div className="settings-grid">
        {/* Left Column: Configs */}
        <div className="settings-col">
          
          {/* AI Inference Settings */}
          <div className="widget-card">
            <div className="widget-header">
              <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <Sliders size={12} /> MODEL HYPERPARAMETERS
              </span>
            </div>
            <div className="widget-content settings-card-content">
              
              <div className="config-row-group">
                <div className="config-label-desc">
                  <div className="title">SegFormer Confidence Threshold</div>
                  <div className="desc">Minimum confidence score to classify a pixel as a road.</div>
                </div>
                <div className="config-control">
                  <input 
                    type="range" 
                    min="0.1" 
                    max="0.9" 
                    step="0.05" 
                    value={confThreshold}
                    onChange={(e) => setConfThreshold(parseFloat(e.target.value))}
                  />
                  <span className="mono-val">{confThreshold}</span>
                </div>
              </div>

              <div className="config-row-group">
                <div className="config-label-desc">
                  <div className="title">MST Gap Healing Tolerance</div>
                  <div className="desc">Maximum distance (in meters) to heal disconnected road segments.</div>
                </div>
                <div className="config-control">
                  <input 
                    type="range" 
                    min="10" 
                    max="150" 
                    step="5" 
                    value={healingLimit}
                    onChange={(e) => setHealingLimit(parseInt(e.target.value))}
                  />
                  <span className="mono-val">{healingLimit}m</span>
                </div>
              </div>

            </div>
          </div>

          {/* Connection Settings */}
          <div className="widget-card">
            <div className="widget-header">
              <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <Server size={12} /> API & WEBSOCKET CONNECTIONS
              </span>
            </div>
            <div className="widget-content settings-card-content">
              
              <div className="input-group">
                <label>FastAPI Host URL</label>
                <input 
                  type="text" 
                  value={apiUrl} 
                  onChange={(e) => setApiUrl(e.target.value)}
                />
              </div>

              <div className="input-group" style={{ marginTop: 12 }}>
                <label>WebSocket Server URL</label>
                <input 
                  type="text" 
                  value={wsUrl} 
                  onChange={(e) => setWsUrl(e.target.value)}
                />
              </div>

              <div className="toggle-row" style={{ marginTop: 16 }}>
                <div className="config-label-desc">
                  <div className="title">Auto-Reconnect WebSockets</div>
                  <div className="desc">Automatically attempt connection retry on drop.</div>
                </div>
                <Toggle on={autoRec} onChange={() => setAutoRec(!autoRec)} />
              </div>

              <div className="toggle-row" style={{ marginTop: 12 }}>
                <div className="config-label-desc">
                  <div className="title">Enable In-Memory Cache</div>
                  <div className="desc">Cache NetworkX graphs in RAM for sub-millisecond API responses.</div>
                </div>
                <Toggle on={cacheEnabled} onChange={() => setCacheEnabled(!cacheEnabled)} />
              </div>

            </div>
          </div>

          <button className="action-btn save-btn">
            <Save size={16} /> Save Configurations
          </button>

        </div>

        {/* Right Column: Diagnostics */}
        <div className="settings-col">
          
          <div className="widget-card">
            <div className="widget-header">
              <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <Cpu size={12} /> SYSTEM DIAGNOSTICS
              </span>
            </div>
            <div className="widget-content diagnostics-content">
              
              <div className="diag-row">
                <span className="label">GPU Acceleration</span>
                <span className="val green">NVIDIA RTX 4090 (Active)</span>
              </div>

              <div className="diag-row">
                <span className="label">CUDA Version</span>
                <span className="val mono">12.1</span>
              </div>

              <div className="diag-row">
                <span className="label">Python Backend</span>
                <span className="val">FastAPI v0.110.0</span>
              </div>

              <div className="diag-row">
                <span className="label">Graph Cache</span>
                <span className="val mono">14.2 MB (Healthy)</span>
              </div>

              <div className="diag-row">
                <span className="label">Database Status</span>
                <span className="val green">PostgreSQL (Connected)</span>
              </div>

              <div className="diag-row">
                <span className="label">System Load</span>
                <span className="val">CPU: 4.2% | RAM: 18.4%</span>
              </div>

            </div>
          </div>

        </div>

      </div>
    </div>
  );
}
