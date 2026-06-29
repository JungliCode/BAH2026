import React, { useState } from 'react';
import { Bell, AlertTriangle, Info, CheckCircle, Radio } from 'lucide-react';
import './AlertsTab.css';

interface AlertItem {
  id: string;
  severity: 'Critical' | 'Warning' | 'Info';
  message: string;
  location: string;
  time: string;
  status: 'Active' | 'Acknowledged';
}

const INITIAL_ALERTS: AlertItem[] = [
  { id: '1', severity: 'Critical', message: 'Severe flooding at Outer Ring Road, Silk Board Junction. Fiedler value dropped below warning threshold.', location: '12.9240° N, 77.6204° E', time: '5 mins ago', status: 'Active' },
  { id: '2', severity: 'Warning', message: 'Potential road wash-out threat detected near KR Puram Bridge based on high soil moisture Sentinel-2 analysis.', location: '12.9880° N, 77.6960° E', time: '20 mins ago', status: 'Active' },
  { id: '3', severity: 'Info', message: 'Model inference completed successfully for Cartosat-3 Pan-Sharpened image. Road network updated.', location: 'Central Zone', time: '1 hour ago', status: 'Acknowledged' },
  { id: '4', severity: 'Warning', message: 'Water logging detected on Bellary Road. Local detour routes have been calculated.', location: '13.0280° N, 77.5890° E', time: '2 hours ago', status: 'Active' },
  { id: '5', severity: 'Critical', message: 'Bridge structural failure simulated on Hebbal Flyover. Giant component ratio dropped by 12%.', location: '13.0350° N, 77.5970° E', time: '4 hours ago', status: 'Acknowledged' },
];

export default function AlertsTab() {
  const [alerts, setAlerts] = useState<AlertItem[]>(INITIAL_ALERTS);
  const [filter, setFilter] = useState<string>('All');

  const toggleStatus = (id: string) => {
    setAlerts(prev => prev.map(a => a.id === id ? { ...a, status: a.status === 'Active' ? 'Acknowledged' : 'Active' } : a));
  };

  const filteredAlerts = alerts.filter(a => filter === 'All' || a.severity === filter);

  return (
    <div className="alerts-tab">
      <div className="tab-header">
        <div>
          <h1>Alerts & Warning Log</h1>
          <p>Real-time warning system for road network disruptions and satellite anomaly detection.</p>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="alerts-stats">
        <div className="alert-stat-card critical">
          <div className="num">{alerts.filter(a => a.severity === 'Critical' && a.status === 'Active').length}</div>
          <div className="label">Active Critical</div>
        </div>
        <div className="alert-stat-card warning">
          <div className="num">{alerts.filter(a => a.severity === 'Warning' && a.status === 'Active').length}</div>
          <div className="label">Active Warnings</div>
        </div>
        <div className="alert-stat-card total">
          <div className="num">{alerts.length}</div>
          <div className="label">Total Logs Today</div>
        </div>
      </div>

      {/* Toolbar */}
      <div className="alerts-toolbar">
        <div className="filter-chips">
          {['All', 'Critical', 'Warning', 'Info'].map(sev => (
            <button
              key={sev}
              className={`filter-chip ${filter === sev ? 'active' : ''}`}
              onClick={() => setFilter(sev)}
            >
              {sev}
            </button>
          ))}
        </div>
      </div>

      {/* Alerts List */}
      <div className="alerts-list">
        {filteredAlerts.map(alert => (
          <div key={alert.id} className={`alert-row-card ${alert.severity.toLowerCase()} ${alert.status.toLowerCase()}`}>
            <div className="alert-icon-wrap">
              {alert.severity === 'Critical' && <AlertTriangle className="icon-crit" />}
              {alert.severity === 'Warning' && <Bell className="icon-warn" />}
              {alert.severity === 'Info' && <Info className="icon-info" />}
            </div>
            
            <div className="alert-body">
              <div className="alert-meta">
                <span className={`sev-label ${alert.severity.toLowerCase()}`}>{alert.severity}</span>
                <span className="location">📍 {alert.location}</span>
                <span className="time">🕒 {alert.time}</span>
              </div>
              <div className="alert-msg">{alert.message}</div>
            </div>

            <div className="alert-actions">
              <button 
                className={`btn-action-ack ${alert.status === 'Acknowledged' ? 'ack' : ''}`}
                onClick={() => toggleStatus(alert.id)}
              >
                {alert.status === 'Active' ? 'Acknowledge' : 'Acknowledged ✓'}
              </button>
              <button className="btn-action-broadcast" title="Broadcast to Bhuvan Portal">
                <Radio size={14} /> Broadcast
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
