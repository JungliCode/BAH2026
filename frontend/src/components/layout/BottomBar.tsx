// components/layout/BottomBar.tsx
// =================================
// Status strip at the bottom of the dashboard.
// Shows data source, model, node/edge counts, metrics, last updated.
// Reads live from the Zustand store — updates independently on API refresh.

import React from 'react'
import './BottomBar.css'
import { useAppStore } from '@/store/appStore'

export default function BottomBar() {
  const stats = useAppStore((s) => s.graphStats)
  const report = useAppStore((s) => s.resilienceReport)

  const now = new Date().toLocaleString('en-IN', {
    timeZone: 'Asia/Kolkata',
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hour12: false,
  })

  return (
    <footer className="bottombar" role="contentinfo" aria-label="Status bar">
      <div className="bstat">
        Data source&nbsp;
        <span className="bstat-val">Cartosat-3 (0.25m) + Sentinel-2</span>
      </div>

      <div className="bstat-sep" />

      <div className="bstat">
        Model&nbsp;
        <span className="bstat-val">SegFormer-B2 fine-tuned</span>
      </div>

      <div className="bstat-sep" />

      <div className="bstat">
        Nodes&nbsp;
        <span className="bstat-val">
          {stats ? stats.n_nodes.toLocaleString('en-IN') : '—'}
        </span>
      </div>

      <div className="bstat-sep" />

      <div className="bstat">
        Edges&nbsp;
        <span className="bstat-val">
          {stats ? stats.n_edges.toLocaleString('en-IN') : '—'}
        </span>
      </div>

      <div className="bstat-sep" />

      <div className="bstat">
        Connectivity&nbsp;
        <span className="bstat-val">
          {report
            ? `${(report.giant_component_ratio * 100).toFixed(1)}%`
            : '—'}
        </span>
      </div>

      <div className="bstat-sep" />

      <div className="bstat">
        Fiedler λ₂&nbsp;
        <span className="bstat-val">
          {report ? report.fiedler_value.toFixed(4) : '—'}
        </span>
      </div>

      <div className="bstat-sep" />

      <div className="bstat">
        Last updated&nbsp;
        <span className="bstat-val">{now} IST</span>
      </div>
    </footer>
  )
}
