// components/layout/TabBar.tsx — Updated for new TabId type

import React from 'react'
import './TabBar.css'
import type { TabId } from '@/store/appStore'

interface Tab { id: TabId; icon: string; label: string }

const TABS: Tab[] = [
  { id: 'map',       icon: '🗺',  label: 'Road Map' },
  { id: 'graph',     icon: '📊',  label: 'Graph Analysis' },
  { id: 'stress',    icon: '⚡',  label: 'Stress Test' },
  { id: 'satellite', icon: '🛰',  label: 'Satellite View' },
  { id: 'report',    icon: '📋',  label: 'Report' },
]

interface Props { activeTab: TabId; onChange: (id: TabId) => void }

export default function TabBar({ activeTab, onChange }: Props) {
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
