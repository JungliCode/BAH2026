// store/appStore.ts — Complete Zustand store, sliced by concern
// No cross-tab re-renders: each slice is independently subscribed.

import { create } from 'zustand'
import { devtools } from 'zustand/middleware'

// ── Domain types ────────────────────────────────────────────────────────────

export interface GraphStats {
  n_nodes: number
  n_edges: number
  n_components: number
  is_connected: boolean
  avg_degree: number
  total_length_km: number
}

export interface ResilienceReport {
  fiedler_value: number
  giant_component_ratio: number
  connectivity_ratio: number
  n_components: number
  avg_clustering: number
  global_efficiency: number
  n_nodes: number
  n_edges: number
  alert: string | null
  is_healthy: boolean
  computed_at?: string
}

export interface SimulationResult {
  removed: string
  remove_type: 'node' | 'edge'
  scenario: string
  fiedler_drop: number
  fiedler_before: number
  fiedler_after: number
  n_components_before: number
  n_components_after: number
  path_length_increase_pct: number
  disconnected_nodes: string[]
  alt_route_found: boolean
}

export interface Alert {
  id: string
  severity: 'info' | 'warning' | 'critical'
  message: string
  timestamp: number
}

export interface CriticalNode {
  node_id: string
  lat: number
  lon: number
  betweenness: number
  closeness: number
  eigenvector?: number
  flood_risk_score: number
  criticality_score: number
  rank: number
  name?: string        // landmark name if available
  degree?: number
}

export interface PipelineStage {
  stage: number
  name: string
  status: 'pending' | 'running' | 'done' | 'failed' | 'skipped'
  started_at?: string
  completed_at?: string
  duration_s?: number
  output_files?: string[]
  error?: string
}

export interface LayerState {
  criticalRoads: boolean
  highRiskNodes: boolean
  roadNetwork: boolean
  floodZones: boolean
  demElevation: boolean
  satelliteImg: boolean
}

export type SimScenario = 'flood' | 'earthquake' | 'targeted'
export type TabId = 'map' | 'graph' | 'stress' | 'satellite' | 'report'

// ── Store interface ──────────────────────────────────────────────────────────

interface AppStore {
  // ── Global / WS ────────────────────────────────────────────────────────────
  wsConnected: boolean
  setWsConnected: (v: boolean) => void

  // ── Tab 1: Map ─────────────────────────────────────────────────────────────
  graphStats: GraphStats | null
  setGraphStats: (s: GraphStats) => void
  layers: LayerState
  toggleLayer: (key: keyof LayerState) => void
  activeZone: string
  setActiveZone: (z: string) => void

  // ── Tab 2: Graph Analysis ──────────────────────────────────────────────────
  resilienceReport: ResilienceReport | null
  setResilienceReport: (r: ResilienceReport) => void
  criticalNodes: CriticalNode[]
  setCriticalNodes: (n: CriticalNode[]) => void

  // ── Tab 3: Stress Test ─────────────────────────────────────────────────────
  selectedNode: string | null
  setSelectedNode: (id: string | null) => void
  simulationResult: SimulationResult | null
  setSimulationResult: (r: SimulationResult | null) => void
  simulating: boolean
  setSimulating: (v: boolean) => void
  scenario: SimScenario
  setScenario: (s: SimScenario) => void

  // ── Tab 5: Pipeline ────────────────────────────────────────────────────────
  pipelineStages: PipelineStage[]
  setPipelineStages: (stages: PipelineStage[]) => void
  runningStage: number | null
  setRunningStage: (n: number | null) => void

  // ── Global Alerts ──────────────────────────────────────────────────────────
  alerts: Alert[]
  addAlert: (a: Omit<Alert, 'id' | 'timestamp'>) => void
  dismissAlert: (id: string) => void
  clearAlerts: () => void
}

let alertId = 0

export const useAppStore = create<AppStore>()(
  devtools(
    (set) => ({
      // ── WS ───────────────────────────────────────────────────────────────
      wsConnected: false,
      setWsConnected: (v) => set({ wsConnected: v }),

      // ── Map ──────────────────────────────────────────────────────────────
      graphStats: null,
      setGraphStats: (s) => set({ graphStats: s }),
      layers: {
        criticalRoads: true,
        highRiskNodes: true,
        roadNetwork: true,
        floodZones: false,
        demElevation: false,
        satelliteImg: false,
      },
      toggleLayer: (key) =>
        set((s) => ({ layers: { ...s.layers, [key]: !s.layers[key] } })),
      activeZone: 'All zones',
      setActiveZone: (z) => set({ activeZone: z }),

      // ── Graph Analysis ────────────────────────────────────────────────────
      resilienceReport: null,
      setResilienceReport: (r) => set({ resilienceReport: r }),
      criticalNodes: [],
      setCriticalNodes: (n) => set({ criticalNodes: n }),

      // ── Stress Test ───────────────────────────────────────────────────────
      selectedNode: null,
      setSelectedNode: (id) => set({ selectedNode: id, simulationResult: null }),
      simulationResult: null,
      setSimulationResult: (r) => set({ simulationResult: r }),
      simulating: false,
      setSimulating: (v) => set({ simulating: v }),
      scenario: 'flood',
      setScenario: (s) => set({ scenario: s }),

      // ── Pipeline ──────────────────────────────────────────────────────────
      pipelineStages: [],
      setPipelineStages: (stages) => set({ pipelineStages: stages }),
      runningStage: null,
      setRunningStage: (n) => set({ runningStage: n }),

      // ── Alerts ────────────────────────────────────────────────────────────
      alerts: [],
      addAlert: (a) =>
        set((s) => ({
          alerts: [
            ...s.alerts.slice(-19),
            { ...a, id: String(++alertId), timestamp: Date.now() },
          ],
        })),
      dismissAlert: (id) =>
        set((s) => ({ alerts: s.alerts.filter((a) => a.id !== id) })),
      clearAlerts: () => set({ alerts: [] }),
    }),
    { name: 'isro-rr' }
  )
)
