// frontend/src/api/client.ts
// ============================
// Axios client + react-query wrappers for all REST API calls.

import axios from 'axios'
import { useQuery, useMutation } from '@tanstack/react-query'

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: `${BASE_URL}/api/v1`,
  headers: { 'Content-Type': 'application/json' },
  timeout: 30_000,
})

// ── Graph ─────────────────────────────────────────────────────────────────────

export function useGraphStats() {
  return useQuery({
    queryKey: ['graph', 'stats'],
    queryFn: () => apiClient.get('/graph/stats').then((r) => r.data),
    refetchInterval: 60_000,
  })
}

export function useGraphGeoJSON(bbox?: string, limit = 5000) {
  return useQuery({
    queryKey: ['graph', 'geojson', bbox],
    queryFn: () =>
      apiClient.get('/graph/geojson', { params: { bbox, limit } }).then((r) => r.data),
    staleTime: 5 * 60_000,
  })
}

export function useCriticalityMap(topN = 50) {
  return useQuery({
    queryKey: ['graph', 'criticality', topN],
    queryFn: () =>
      apiClient.get('/graph/criticality', { params: { top_n: topN } }).then((r) => r.data),
    staleTime: 10 * 60_000,
  })
}

export function useShortestPath(origin?: string, destination?: string) {
  return useQuery({
    queryKey: ['graph', 'path', origin, destination],
    queryFn: () =>
      apiClient.get('/graph/path', { params: { origin, destination } }).then((r) => r.data),
    enabled: !!origin && !!destination,
  })
}

// ── Analysis ──────────────────────────────────────────────────────────────────

export function useResilienceReport() {
  return useQuery({
    queryKey: ['analysis', 'resilience'],
    queryFn: () => apiClient.get('/analysis/resilience').then((r) => r.data),
    refetchInterval: 30_000,
  })
}

export function useCentrality(metric = 'betweenness', topN = 100) {
  return useQuery({
    queryKey: ['analysis', 'centrality', metric, topN],
    queryFn: () =>
      apiClient.get('/analysis/centrality', { params: { metric, top_n: topN } }).then((r) => r.data),
    staleTime: 10 * 60_000,
  })
}

export function useGatekeeper(topN = 50) {
  return useQuery({
    queryKey: ['analysis', 'gatekeeper', topN],
    queryFn: () =>
      apiClient.get('/analysis/gatekeeper', { params: { top_n: topN } }).then((r) => r.data),
    staleTime: 10 * 60_000,
  })
}

export function useSimulateNode() {
  return useMutation({
    mutationFn: (nodeId: string) =>
      apiClient.post('/analysis/simulate/node', { node_id: nodeId }).then((r) => r.data),
  })
}

// ── Pipeline ──────────────────────────────────────────────────────────────────

export function useRunPipelineStage() {
  return useMutation({
    mutationFn: (stage: number) =>
      apiClient.post(`/pipeline/run/${stage}`).then((r) => r.data),
  })
}

export function usePipelineStages() {
  return useQuery({
    queryKey: ['pipeline', 'stages'],
    queryFn: () => apiClient.get('/pipeline/stages').then((r) => r.data),
  })
}
