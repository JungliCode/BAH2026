// frontend/src/App.tsx
// ====================
// Root component — query client, routing, layout.

import React from 'react'
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import '@/styles/global.css'

import Dashboard from '@/pages/Dashboard'
import { Map, BarChart2, Settings, Activity, Layers } from 'lucide-react'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 2, staleTime: 30_000 },
  },
})

function Layout({ children }: { children: React.ReactNode }) {
  return (
    <div className="layout">
      {/* Sidebar */}
      <nav className="sidebar" style={{ padding: '20px 0' }}>
        {/* Logo */}
        <div style={{ padding: '0 20px 20px', borderBottom: '1px solid var(--border)', marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div style={{
              width: 36, height: 36, borderRadius: 8,
              background: 'linear-gradient(135deg, #00d4ff, #0066ff)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              boxShadow: '0 0 15px rgba(0,212,255,0.3)',
            }}>
              <Activity size={18} color="#fff" />
            </div>
            <div>
              <div style={{ fontWeight: 700, fontSize: '0.9rem' }}>Road Resilience</div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>ISRO BAH 2026</div>
            </div>
          </div>
        </div>

        {/* Nav items */}
        <NavLink to="/" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Map size={16} /> Dashboard
        </NavLink>
        <NavLink to="/analysis" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <BarChart2 size={16} /> Analysis
        </NavLink>
        <NavLink to="/pipeline" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Layers size={16} /> Pipeline
        </NavLink>
        <NavLink to="/settings" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Settings size={16} /> Settings
        </NavLink>

        {/* Footer */}
        <div style={{ marginTop: 'auto', padding: '16px 20px', borderTop: '1px solid var(--border)' }}>
          <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', lineHeight: 1.6 }}>
            <div>Satellite → Road → Graph</div>
            <div>Bengaluru, Karnataka</div>
            <div style={{ marginTop: 4, color: 'var(--color-primary)' }}>v1.0.0</div>
          </div>
        </div>
      </nav>

      {/* Main content */}
      <main className="main" style={{ padding: 0 }}>
        {children}
      </main>
    </div>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/analysis" element={<AnalysisPlaceholder />} />
            <Route path="/pipeline" element={<PipelinePlaceholder />} />
            <Route path="/settings" element={<SettingsPlaceholder />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

const AnalysisPlaceholder = () => (
  <div style={{ padding: 24, color: 'var(--text-muted)' }}>Analysis page — coming soon</div>
)
const PipelinePlaceholder = () => (
  <div style={{ padding: 24, color: 'var(--text-muted)' }}>Pipeline control — coming soon</div>
)
const SettingsPlaceholder = () => (
  <div style={{ padding: 24, color: 'var(--text-muted)' }}>Settings — coming soon</div>
)
