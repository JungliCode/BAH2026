import React from 'react';
import { Sun, Bell } from 'lucide-react';
import './TopBar.css';
import { useAppStore } from '@/store/appStore';
import { Globe, Image as ImageIcon } from 'lucide-react';

interface Props {
  activeTab?: string;
  onTabChange?: (tab: string) => void;
}

export default function TopBar({ activeTab = 'dashboard', onTabChange = () => {} }: Props) {
  const wsConnected = useAppStore((s) => s.wsConnected);

  return (
    <header className="topbar" role="banner">
      <div className="topbar-left" style={{ display: 'flex', alignItems: 'center', gap: '28px' }}>
        <img src="/isro_logo_banner.webp" alt="ISRO Logo" style={{ height: '68px', objectFit: 'contain' }} />
        <div style={{ display: 'flex', flexDirection: 'column', gap: '2px', marginLeft: '8px' }}>
          <div className="topbar-title" style={{ fontSize: '18px', fontWeight: 700, letterSpacing: '-0.5px', color: 'var(--text-primary)' }}>
            Road<span style={{ color: 'var(--brand-blue)' }}>Resilience</span>
          </div>
          <div className="topbar-sub" style={{ fontSize: '10px', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
            Satellite Infrastructure Intelligence
          </div>
        </div>
      </div>
      <div className="topbar-center" style={{ flex: 1, display: 'flex', justifyContent: 'center' }}>
        <div style={{ display: 'flex', background: 'var(--bg-inset)', padding: '4px', borderRadius: '8px', border: '1px solid var(--border-panel)', gap: '4px' }}>
          <button 
            onClick={() => onTabChange('dashboard')}
            style={{ 
              display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 16px', borderRadius: '6px', 
              background: activeTab === 'dashboard' ? 'rgba(14, 165, 233, 0.15)' : 'transparent',
              color: activeTab === 'dashboard' ? 'var(--brand-blue)' : 'var(--text-muted)',
              border: activeTab === 'dashboard' ? '1px solid rgba(14, 165, 233, 0.3)' : '1px solid transparent',
              cursor: 'pointer', fontWeight: 600, fontSize: '13px', transition: 'all 0.2s',
              boxShadow: activeTab === 'dashboard' ? 'var(--shadow-sm)' : 'none'
            }}>
            <Globe size={18} /> Global Network Analysis
          </button>
          <button 
            id="tour-tab-switch"
            onClick={() => onTabChange('local-image')}
            style={{ 
              display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 16px', borderRadius: '6px', 
              background: activeTab === 'local-image' ? 'rgba(14, 165, 233, 0.15)' : 'transparent',
              color: activeTab === 'local-image' ? 'var(--brand-blue)' : 'var(--text-muted)',
              border: activeTab === 'local-image' ? '1px solid rgba(14, 165, 233, 0.3)' : '1px solid transparent',
              cursor: 'pointer', fontWeight: 600, fontSize: '13px', transition: 'all 0.2s',
              boxShadow: activeTab === 'local-image' ? 'var(--shadow-sm)' : 'none'
            }}>
            <ImageIcon size={18} /> Local Image Analysis
          </button>
        </div>
      </div>

      <div className="topbar-right" style={{ display: 'flex', alignItems: 'center', paddingRight: '16px' }}>
        <img src="/file.png" alt="Project Logo" style={{ height: '48px', objectFit: 'contain', borderRadius: '8px', marginRight: '24px', boxShadow: 'var(--shadow-sm)' }} />
        <img src="/ashoka_stambh.webp" alt="Ashoka Stambh" style={{ height: '68px', objectFit: 'contain' }} />
      </div>
    </header>
  );
}
