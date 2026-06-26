// components/layout/TabBar.tsx
// ==============================
// Secondary navigation tab bar (below top bar).
// Each tab renders a different main view; managed by parent via activeTab state.

import React from 'react'
import './TabBar.css'

export type TabId = 'map' | 'graph' | 'stress' | 'satellite' | 'report'

interface Tab {
  id: TabId
  icon: string
  label: string
}

const TABS: Tab[] = [
  { id: 'map',       icon: '🗺',  label: 'Road Map' },
  { id: 'graph',     icon: '📊',  label: 'Graph Analysis' },
  { id: 'stress',    icon: '⚡',  label: 'Stress Test' },
  { id: 'satellite', icon: '🛰',  label: 'Satellite View' },
  { id: 'report',    icon: '📋',  label: 'Report' },
]

interface TabBarProps {
  activeTab: TabId
  onChange: (id: TabId) => void
}

export default function TabBar({ activeTab, onChange }: TabBarProps) {
  return (
    <nav className="tabbar" role="tablist" aria-label="Main navigation">
      {TABS.map((tab, i) => (
        <React.Fragment key={tab.id}>
          {i > 0 && <div className="tab-sep" aria-hidden="true" />}
          <button
            className={`tab-item ${activeTab === tab.id ? 'active' : ''}`}
            role="tab"
            id={`tab-${tab.id}`}
            aria-selected={activeTab === tab.id}
            aria-controls={`panel-${tab.id}`}
            onClick={() => onChange(tab.id)}
          >
            <span aria-hidden="true">{tab.icon}</span>
            {tab.label}
          </button>
        </React.Fragment>
      ))}
    </nav>
  )
}
