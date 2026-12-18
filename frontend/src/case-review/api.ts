import { queryOptions, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../shared/api/http'
import type { CaseDetail, CaseSummary, RunAccepted, RunEvent } from '../shared/api/types'

const QUEUE_POLL_MS = 10_000

export const caseKeys = {
  queue: () => ['cases'] as const,
  detail: (caseId: string) => ['cases', caseId] as const,
  runEvents: (runId: string) => ['runs', runId, 'events'] as const,
  agentMessages: (caseId: string) => ['cases', caseId, 'agent-messages'] as const,
}

export const queueQuery = queryOptions({
  queryKey: caseKeys.queue(),
  queryFn: () => api<CaseSummary[]>('/cases'),
  refetchInterval: QUEUE_POLL_MS,
})

export const caseQuery = (caseId: string) =>
  queryOptions({
    queryKey: caseKeys.detail(caseId),
    queryFn: () => api<CaseDetail>(`/cases/${caseId}`),
  })

export const runEventsQuery = (runId: string) =>
  queryOptions({
    queryKey: caseKeys.runEvents(runId),
    queryFn: () => Promise.resolve<RunEvent[]>([]),
    staleTime: Infinity,
  })

export function useRunAgain(caseId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api<RunAccepted>(`/cases/${caseId}/run`, { method: 'POST' }),
    onSettled: () => queryClient.invalidateQueries({ queryKey: caseKeys.detail(caseId) }),
  })
}
