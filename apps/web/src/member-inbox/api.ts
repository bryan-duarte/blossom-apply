import { mutationOptions, queryOptions } from '@tanstack/react-query'
import { api } from '../shared/api/http'
import type {
  MemberAccount,
  MemberConversation,
  MemberConversationSummary,
  NewMessage,
} from '../shared/api/types'

const THREAD_POLL_MS = 5000
const LIST_POLL_MS = 10_000

export const inboxKeys = {
  all: ['member-conversations'] as const,
  thread: (id: number) => ['member-conversations', id] as const,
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

export const sendMessageMutation = mutationOptions({
  mutationFn: (message: NewMessage) =>
    api<MemberConversation>('/member/conversations', { method: 'POST', body: message }),
})
