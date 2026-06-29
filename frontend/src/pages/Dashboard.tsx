import React, { useState, Suspense, lazy } from 'react';
import { LoadingPane } from '@/components/shared';

// ── Layout chrome ──────────────────────────────────────────────────────────
import TopBar from '@/components/layout/TopBar';
import Sidebar from '@/components/layout/Sidebar';

// ── Views ──────────────────────────────────────────────────────────────────
import GridDashboard from '@/pages/GridDashboard';

// ── Other tabs (lazy loaded placeholders for now) ──────────────────────────

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<string>('dashboard');

  return (
    <div style={{ display: 'flex', flexDirection: 'row', height: '100vh', width: '100vw', overflow: 'hidden', background: 'var(--bg-void)', color: 'var(--text-primary)' }}>
      
      {/* Sidebar Navigation */}
      <Sidebar activeTab={activeTab} onChange={setActiveTab} />

      {/* Main Content Area */}
      <div style={{ display: 'flex', flexDirection: 'column', flex: 1, minWidth: 0 }}>
        <TopBar />
        
        <main style={{ display: 'flex', flex: 1, minHeight: 0, overflow: 'hidden' }}>
          <Suspense fallback={<LoadingPane text="Loading module…" />}>
            
            {activeTab === 'dashboard' && <GridDashboard />}

            {/* Render other views if selected from sidebar */}

          </Suspense>
        </main>
      </div>
    </div>
  );
}
