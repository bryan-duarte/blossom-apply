import { mutationOptions, queryOptions } from '@tanstack/react-query'
import { api } from '../shared/api/http'
import type {
  MemberAccount,
  MemberConversation,
  MemberConversationSummary,
  NewMessage,
  PipelineProgress,
} from '../shared/api/types'

const THREAD_POLL_MS = 5000
const LIST_POLL_MS = 10_000
// Fast while the pipeline works, so each step shows when it starts.
const LIVE_POLL_MS = 1500

export const inboxKeys = {
  all: ['member-conversations'] as const,
  thread: (id: number) => ['member-conversations', id] as const,
  progress: (id: number) => ['member-conversations', id, 'progress'] as const,
  account: ['member-account'] as const,
}

export const accountQuery = queryOptions({
  queryKey: inboxKeys.account,
  queryFn: () => api<MemberAccount>('/member/account'),
})

export const conversationsQuery = queryOptions({
  queryKey: inboxKeys.all,
  queryFn: () => api<MemberConversationSummary[]>('/member/conversations'),
  refetchInterval: LIST_POLL_MS,
})

export const threadQuery = (id: number) =>
  queryOptions({
    queryKey: inboxKeys.thread(id),
    queryFn: () => api<MemberConversation>(`/member/conversations/${id}`),
    refetchInterval: (query) => (query.state.data?.step === 'answered' ? false : THREAD_POLL_MS),
  })

export const progressQuery = (id: number) =>
  queryOptions({
    queryKey: inboxKeys.progress(id),
    queryFn: () => api<PipelineProgress>(`/member/conversations/${id}/progress`),
    refetchInterval: (query) => {
      const stage = query.state.data?.stage
      if (stage === 'closed') return false
      return stage === 'with_team' ? THREAD_POLL_MS : LIVE_POLL_MS
    },
  })

export const sendMessageMutation = mutationOptions({
  mutationFn: (message: NewMessage) =>
    api<MemberConversation>('/member/conversations', { method: 'POST', body: message }),
})
