// api/pipeline.api.ts — /pipeline/* React-Query hooks

import { useQuery, useMutation } from '@tanstack/react-query'
import { api } from './client'
import type { PipelineStage } from '@/store/appStore'

const STAGE_NAMES: Record<number, string> = {
  1: 'Data Ingestion',
  2: 'Preprocessing',
  3: 'Model Training',
  4: 'Inference',
  5: 'Post-processing',
  6: 'Graph Construction',
  7: 'Analysis & Export',
}

export function usePipelineStages() {
  return useQuery<{ stages: PipelineStage[] }>({
    queryKey: ['pipeline', 'stages'],
    queryFn: () => api.get('/pipeline/stages').then((r) => r.data),
    refetchInterval: 5_000,
    placeholderData: {
      stages: [1,2,3,4,5,6,7].map((n) => ({
        stage: n,
        name: STAGE_NAMES[n],
        status: n <= 2 ? 'done' : n === 3 ? 'running' : 'pending' as any,
        duration_s: n === 1 ? 45 : n === 2 ? 312 : undefined,
      })),
    },
  })
}

export function useRunPipelineStage() {
  return useMutation<{ task_id: string; stage: number }, Error, number>({
    mutationFn: (stage) => api.post(`/pipeline/run/${stage}`).then((r) => r.data),
  })
}

export function usePollTaskStatus(taskId: string | null) {
  return useQuery<{ state: string; result?: any; error?: string }>({
    queryKey: ['pipeline', 'task', taskId],
    queryFn: () => api.get(`/pipeline/task/${taskId}`).then((r) => r.data),
    enabled: !!taskId,
    refetchInterval: 3_000,
  })
}
