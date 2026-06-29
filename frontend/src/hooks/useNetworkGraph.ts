import { useQuery } from '@tanstack/react-query';
import { api } from '../api/client';

export function useNetworkGraph() {
  const edgesQuery = useQuery({
    queryKey: ['graph', 'edges'],
    queryFn: () => api.get('/graph/edges').then((r: any) => r.data),
    placeholderData: { type: 'FeatureCollection', features: [] },
    retry: false
  });

  const centralityQuery = useQuery({
    queryKey: ['analysis', 'centrality', 'betweenness'],
    queryFn: () => api.get('/analysis/centrality', { params: { metric: 'betweenness', top_n: 500 } }).then((r: any) => r.data),
    retry: false
  });

  return {
    edges: edgesQuery.data,
    centrality: centralityQuery.data,
    isLoading: edgesQuery.isLoading || centralityQuery.isLoading,
  };
}
