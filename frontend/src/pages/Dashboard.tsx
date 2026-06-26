// frontend/src/pages/Dashboard.tsx
// ==================================
// Main entry point for the Dashboard layout.
// Assembles LeftPanel, MapArea, RightPanel, TopBar, and BottomBar into the exact
// 3-column + top/bottom flex grid matching the ISRO mockup.

import React, { useState } from 'react'
import TopBar from '@/components/layout/TopBar'
import TabBar, { TabId } from '@/components/layout/TabBar'
import BottomBar from '@/components/layout/BottomBar'
import LeftPanel from '@/components/panels/LeftPanel'
import MapArea from '@/components/panels/MapArea'
import RightPanel from '@/components/panels/RightPanel'

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<TabId>('map')

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', width: '100vw' }}>
      
      <TopBar />
      <TabBar activeTab={activeTab} onChange={setActiveTab} />
      
      {/* ── Main content area ── */}
      <main style={{ 
        display: 'flex', 
        flex: 1, 
        minHeight: 0, 
        overflow: 'hidden',
        background: 'var(--bg-void)' 
      }}>
        {activeTab === 'map' ? (
          <>
            <LeftPanel />
            <MapArea />
            <RightPanel />
          </>
        ) : (
          <div style={{ padding: 24, color: 'var(--text-muted)' }}>
            Module '{activeTab}' is currently under development for ISRO BAH 2026.
          </div>
        )}
      </main>

      <BottomBar />

    </div>
  )
}
