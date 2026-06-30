import React, { useState, useEffect, Suspense } from 'react';
import { LoadingPane } from '@/components/shared';

// ── Layout chrome ──────────────────────────────────────────────────────────
import TopBar from '@/components/layout/TopBar';

import GridDashboard from '@/pages/GridDashboard';
import LocalImageDashboard, { type LocalImageData, type LocalViewMode } from '@/pages/LocalImageDashboard';

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<string>(() => localStorage.getItem('activeTab') || 'dashboard');
  
  useEffect(() => {
    localStorage.setItem('activeTab', activeTab);
  }, [activeTab]);

  const [localImageData, setLocalImageData] = useState<LocalImageData>({ roadMaskB64: null, skeletonB64: null, originalImageUrl: null });
  const [selectedLocalView, setSelectedLocalView] = useState<LocalViewMode>('original');

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', width: '100vw', overflow: 'hidden', background: 'var(--bg-void)', color: 'var(--text-primary)' }}>
      
      <TopBar activeTab={activeTab} onTabChange={setActiveTab} />
      
      <main style={{ display: 'flex', flex: 1, minHeight: 0, overflow: 'hidden' }}>
        <Suspense fallback={<LoadingPane text="Loading module…" />}>
          
          {activeTab === 'dashboard' && <GridDashboard />}
          {activeTab === 'local-image' && (
            <LocalImageDashboard 
              onImageDataChange={setLocalImageData} 
              selectedView={selectedLocalView}
              onViewChange={setSelectedLocalView}
            />
          )}

        </Suspense>
      </main>
    </div>
  );
}

