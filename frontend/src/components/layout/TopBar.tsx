import React from 'react';
import { Sun, Bell } from 'lucide-react';
import './TopBar.css';
import { useAppStore } from '@/store/appStore';

export default function TopBar() {
  const wsConnected = useAppStore((s) => s.wsConnected);

  return (
    <header className="topbar" role="banner">
      <div className="topbar-left">
        <div>
          <div className="topbar-title"><span>Road</span>Resilience</div>
          <div className="topbar-sub">
            ISRO Satellite Intelligence for Disaster Resilient Infrastructure
          </div>
        </div>
      </div>

      <div className="topbar-right">
      </div>
    </header>
  );
}
