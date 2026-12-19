import {
  infiniteQueryOptions,
  queryOptions,
  useMutation,
  useQueryClient,
} from '@tanstack/react-query'
import { api } from '../shared/api/http'
import type {
  AgentExchange,
  CaseDetail,
  CasePage,
  CaseStatus,
  DecisionCommand,
  DecisionResult,
  RunAccepted,
  RunEvent,
} from '../shared/api/types'

// Short, so a new case and each status change show within seconds on every screen.
const QUEUE_POLL_MS = 3000
const CASE_POLL_MS = 3000
// Statuses that change without a run event: the checks, the start of a run, the payout.
const MOVING_STATUSES: CaseStatus[] = ['screening', 'ready', 'investigating', 'refund_pending']

export const caseKeys = {
  queue: () => ['cases'] as const,
  queueList: (includeResolved: boolean) => ['cases', 'list', { includeResolved }] as const,
  detail: (caseId: string) => ['cases', caseId] as const,
  runEvents: (runId: string) => ['runs', runId, 'events'] as const,
  agentMessages: (caseId: string) => ['cases', caseId, 'agent-messages'] as const,
}

// The first page of open cases, with the count of every status: enough for the sidebar and
// the rules preview.
export const queueQuery = queryOptions({
  queryKey: [...caseKeys.queue(), 'first'] as const,
  queryFn: () => api<CasePage>('/cases'),
  refetchInterval: QUEUE_POLL_MS,
})

// The case list loads 50 cases at a time; resolved cases only when asked.
export const queueListQuery = (includeResolved: boolean) =>
  infiniteQueryOptions({
    queryKey: caseKeys.queueList(includeResolved),
    queryFn: ({ pageParam }) => {
      const params = new URLSearchParams({ include_resolved: String(includeResolved) })
      if (pageParam) params.set('cursor', pageParam)
      return api<CasePage>(`/cases?${params.toString()}`)
    },
    initialPageParam: null as string | null,
    getNextPageParam: (lastPage) => lastPage.next_cursor,
    refetchInterval: QUEUE_POLL_MS,
  })

export const caseQuery = (caseId: string) =>
  queryOptions({
    queryKey: caseKeys.detail(caseId),
    queryFn: () => api<CaseDetail>(`/cases/${caseId}`),
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status && MOVING_STATUSES.includes(status) ? CASE_POLL_MS : false
    },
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

export type DecisionVariables = { idempotencyKey: string; body: DecisionCommand }

export function useDecision(caseId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    scope: { id: `case-${caseId}` },
    mutationFn: ({ idempotencyKey, body }: DecisionVariables) =>
      api<DecisionResult>(`/cases/${caseId}/decision`, {
        method: 'POST',
        body,
        idempotencyKey,
      }),
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: caseKeys.detail(caseId) })
      void queryClient.invalidateQueries({ queryKey: caseKeys.queue() })
    },
  })
}

export const agentMessagesQuery = (caseId: string) =>
  queryOptions({
    queryKey: caseKeys.agentMessages(caseId),
    queryFn: () => api<AgentExchange[]>(`/cases/${caseId}/agent-messages`),
  })

export function useAskAgent(caseId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (text: string) =>
      api<RunAccepted>(`/cases/${caseId}/agent-messages`, { method: 'POST', body: { text } }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: caseKeys.detail(caseId) })
      void queryClient.invalidateQueries({ queryKey: caseKeys.agentMessages(caseId) })
    },
  })
}
