// frontend/src/store/appStore.ts
// =================================
// Zustand global state — graph data, alerts, simulation state.
// Keeping state here decouples API calls from component trees.

import { create } from 'zustand'
import { devtools } from 'zustand/middleware'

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
}

export interface SimulationResult {
  removed: string
  fiedler_drop: number
  fiedler_before: number
  fiedler_after: number
  n_components_before: number
  n_components_after: number
  path_length_increase_pct: number
  disconnected_nodes: string[]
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
  flood_risk_score: number
  criticality_score: number
  rank: number
}

export interface LayerState {
  criticalRoads: boolean
  highRiskNodes: boolean
  roadNetwork: boolean
  floodZones: boolean
  demElevation: boolean
  satelliteImg: boolean
}

interface AppState {
  // Connection
  wsConnected: boolean
  setWsConnected: (v: boolean) => void

  // Graph
  graphStats: GraphStats | null
  setGraphStats: (s: GraphStats) => void

  // Resilience
  resilienceReport: ResilienceReport | null
  setResilienceReport: (r: ResilienceReport) => void

  // Critical nodes
  criticalNodes: CriticalNode[]
  setCriticalNodes: (nodes: CriticalNode[]) => void

  // Simulation
  selectedNode: string | null
  setSelectedNode: (id: string | null) => void
  simulationResult: SimulationResult | null
  setSimulationResult: (r: SimulationResult | null) => void
  simulating: boolean
  setSimulating: (v: boolean) => void

  // Alerts
  alerts: Alert[]
  addAlert: (alert: Omit<Alert, 'id' | 'timestamp'>) => void
  dismissAlert: (id: string) => void
  clearAlerts: () => void

  // Map layers and Zone
  layers: LayerState
  toggleLayer: (key: keyof LayerState) => void
  activeZone: string
  setActiveZone: (zone: string) => void
}

let alertIdCounter = 0

export const useAppStore = create<AppState>()(
  devtools(
    (set, get) => ({
      // Connection
      wsConnected: false,
      setWsConnected: (v) => set({ wsConnected: v }),

      // Graph
      graphStats: null,
      setGraphStats: (s) => set({ graphStats: s }),

      // Resilience
      resilienceReport: null,
      setResilienceReport: (r) => set({ resilienceReport: r }),

      // Critical nodes
      criticalNodes: [],
      setCriticalNodes: (nodes) => set({ criticalNodes: nodes }),

      // Simulation
      selectedNode: null,
      setSelectedNode: (id) => set({ selectedNode: id, simulationResult: null }),
      simulationResult: null,
      setSimulationResult: (r) => set({ simulationResult: r }),
      simulating: false,
      setSimulating: (v) => set({ simulating: v }),

      // Alerts
      alerts: [],
      addAlert: (alert) =>
        set((state) => ({
          alerts: [
            ...state.alerts.slice(-19), // keep last 20
            { ...alert, id: String(++alertIdCounter), timestamp: Date.now() },
          ],
        })),
      dismissAlert: (id) =>
        set((state) => ({ alerts: state.alerts.filter((a) => a.id !== id) })),
      clearAlerts: () => set({ alerts: [] }),

      // Map layers and Zone
      layers: {
        criticalRoads: true,
        highRiskNodes: true,
        roadNetwork: true,
        floodZones: false,
        demElevation: false,
        satelliteImg: false,
      },
      toggleLayer: (key) =>
        set((s) => ({
          layers: { ...s.layers, [key]: !s.layers[key] },
        })),
      activeZone: 'All zones',
      setActiveZone: (zone) => set({ activeZone: zone }),
    }),
    { name: 'road-resilience' }
  )
)
