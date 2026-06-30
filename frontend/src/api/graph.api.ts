// api/graph.api.ts — /graph/* React-Query hooks

import { useQuery } from '@tanstack/react-query'
import { api } from './client'
import type { GraphStats, CriticalNode } from '@/store/appStore'

export function useGraphStats() {
  return useQuery<GraphStats>({
    queryKey: ['graph', 'stats'],
    queryFn: () => api.get('/graph/stats').then((r) => r.data),
    refetchInterval: 60_000,
    placeholderData: {
      n_nodes: 4821, n_edges: 6234, n_components: 1,
      is_connected: true, avg_degree: 2.58, total_length_km: 892,
    },
  })
}

export function useGraphGeoJSON(enabled = true, sessionId = 'default') {
  return useQuery({
    queryKey: ['graph', 'geojson', sessionId],
    queryFn: () => api.get('/graph/geojson', { params: { limit: 5000, session_id: sessionId } }).then((r) => r.data),
    staleTime: 5 * 60_000,
    enabled,
  })
}

export function useCriticalityMap(topN = 50) {
  return useQuery<{ features: any[] }>({
    queryKey: ['graph', 'criticality', topN],
    queryFn: () => api.get('/graph/criticality', { params: { top_n: topN } }).then((r) => r.data),
    staleTime: 10 * 60_000,
    placeholderData: { features: [] },
  })
}

export function useRealtimeExtraction(bbox: string | null) {
  return useQuery<{ type: 'FeatureCollection', features: any[] }>({
    queryKey: ['graph', 'extract', bbox],
    queryFn: () => api.get('/graph/extract', { params: { bbox } }).then((r) => r.data),
    enabled: !!bbox,
    staleTime: Infinity, // Prevent auto refetching to keep the previously analyzed bbox
    refetchOnWindowFocus: false,
    refetchOnMount: false,
    refetchOnReconnect: false,
  })
}

export function useShortestPath(origin: string | null, dest: string | null, avoidNode?: string | null) {
  return useQuery({
    queryKey: ['graph', 'path', origin, dest, avoidNode],
    queryFn: () => api.get('/graph/path', { params: { origin, destination: dest, avoid_node: avoidNode } }).then((r) => r.data),
    enabled: !!origin && !!dest,
    staleTime: 5 * 60_000,
  })
}
