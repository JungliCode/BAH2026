// api/analysis.api.ts — /analysis/* React-Query hooks

import { useQuery, useMutation } from '@tanstack/react-query'
import { api } from './client'
import type { ResilienceReport, CriticalNode, SimulationResult } from '@/store/appStore'

export function useResilienceReport(sessionId: string = 'default', enabled = true) {
  return useQuery<ResilienceReport>({
    queryKey: ['analysis', 'resilience', sessionId],
    queryFn: () => api.get('/analysis/resilience', { params: { session_id: sessionId } }).then((r) => r.data),
    refetchInterval: 30_000,
    enabled,
    placeholderData: {
      fiedler_value: 0.042, giant_component_ratio: 0.98,
      connectivity_ratio: 0.912, n_components: 1,
      avg_clustering: 0.234, global_efficiency: 0.571,
      n_nodes: 4821, n_edges: 6234, alert: null, is_healthy: true,
    },
  })
}

export function useGatekeeperNodes(topN = 50, bbox: string | null = null, enabled = true, sessionId = 'default') {
  return useQuery<{ nodes: CriticalNode[]; total: number }>({
    queryKey: ['analysis', 'gatekeeper', topN, bbox, sessionId],
    queryFn: () => api.get('/analysis/gatekeeper', { params: { top_n: topN, bbox: bbox || undefined, session_id: sessionId } }).then((r) => r.data),
    staleTime: 10 * 60_000,
    enabled: enabled
  })
}

export function useCentrality(metric: 'betweenness' | 'closeness' | 'eigenvector', topN = 20) {
  return useQuery({
    queryKey: ['analysis', 'centrality', metric, topN],
    queryFn: () =>
      api.get('/analysis/centrality', { params: { metric, top_n: topN } }).then((r) => r.data),
    staleTime: 10 * 60_000,
  })
}

export function useSimulateNode(sessionId: string = 'default') {
  return useMutation<SimulationResult, Error, { node_id: string; scenario: string }>({
    mutationFn: (body) =>
      api.post('/analysis/simulate/node', body, { params: { session_id: sessionId } }).then((r) => r.data),
  })
}

export interface EvaluationMetrics {
  iou: number;
  dice: number;
  r_iou: number;
  precision?: number;
  recall?: number;
  apls?: number;
  connectivity_ratio: number;
  topological_accuracy: number;
  model_nodes: number;
  osm_nodes: number;
  generalisation: string;
}

export function useEvaluationMetrics(bbox: string | null, enabled = true, sessionId = 'default') {
  return useQuery<EvaluationMetrics>({
    queryKey: ['analysis', 'evaluation', bbox, sessionId],
    queryFn: () => api.get('/analysis/evaluation', { params: { bbox: bbox!, session_id: sessionId } }).then((r) => r.data),
    enabled: enabled && !!bbox,
    staleTime: 5 * 60_000,
    retry: false,
  })
}
