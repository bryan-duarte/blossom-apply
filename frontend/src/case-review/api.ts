import { queryOptions, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../shared/api/http'
import type {
  AgentExchange,
  CaseDetail,
  CaseSummary,
  DecisionCommand,
  DecisionResult,
  RunAccepted,
  RunEvent,
} from '../shared/api/types'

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
