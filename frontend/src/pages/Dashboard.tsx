// pages/Dashboard.tsx
// ====================
// Shell: chrome (TopBar + TabBar + BottomBar) + lazy-loaded tab content.
// Each tab is independently mounted when active.

import React, { useState, Suspense, lazy } from 'react'
import type { TabId } from '@/store/appStore'
import { LoadingPane } from '@/components/shared'

// ── Layout chrome ──────────────────────────────────────────────────────────
import TopBar from '@/components/layout/TopBar'
import TabBar from '@/components/layout/TabBar'
import BottomBar from '@/components/layout/BottomBar'

// ── Tab 1: Road Map ────────────────────────────────────────────────────────
import MapLeftPanel from '@/components/tabs/map/MapLeftPanel'
import MapCanvas from '@/components/tabs/map/MapCanvas'
import MapRightPanel from '@/components/tabs/map/MapRightPanel'

// ── Other tabs (lazy loaded) ───────────────────────────────────────────────
const GraphAnalysisTab = lazy(() => import('@/components/tabs/graph/GraphAnalysisTab'))
const StressTestTab = lazy(() => import('@/components/tabs/stress/StressTestTab'))
const SatelliteTab = lazy(() => import('@/components/tabs/satellite/SatelliteTab'))
const ReportTab = lazy(() => import('@/components/tabs/report/ReportTab'))

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<TabId>('map')

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', width: '100vw', overflow: 'hidden', background: '#0a0e1a', color: '#e2e8f0' }}>

      <TopBar />
      <TabBar activeTab={activeTab} onChange={setActiveTab} />

      <main style={{ display: 'flex', flex: 1, minHeight: 0, overflow: 'hidden' }}>
        <Suspense fallback={<LoadingPane text="Loading module…" />}>

          {/* Tab 1 — Road Map: always mounted (fastest path) */}
          <div style={{ display: activeTab === 'map' ? 'contents' : 'none' }}>
            <MapLeftPanel />
            <MapCanvas />
            <MapRightPanel />
          </div>

          {/* Tab 2 — Graph Analysis */}
          {activeTab === 'graph' && <GraphAnalysisTab />}

          {/* Tab 3 — Stress Test */}
          {activeTab === 'stress' && <StressTestTab />}

          {/* Tab 4 — Satellite View */}
          {activeTab === 'satellite' && <SatelliteTab />}

          {/* Tab 5 — Report */}
          {activeTab === 'report' && (
            <div style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
              <ReportTab />
            </div>
          )}

        </Suspense>
      </main>

      <BottomBar />
    </div>
  )
}
