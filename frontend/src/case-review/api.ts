import { queryOptions } from '@tanstack/react-query'
import { api } from '../shared/api/http'
import type { CaseSummary } from '../shared/api/types'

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
