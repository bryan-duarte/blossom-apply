import { queryOptions, useMutation, useQueryClient } from '@tanstack/react-query'
import { api, apiUpload } from '../shared/api/http'
import type { PolicyDocumentView, RuleSet, RuleSetsView, RuleValues } from '../shared/api/types'

export const rulesKeys = {
  rules: ['policies', 'rules'] as const,
  documents: ['policies', 'documents'] as const,
}

export const rulesQuery = queryOptions({
  queryKey: rulesKeys.rules,
  queryFn: () => api<RuleSetsView>('/policies/rules'),
})

export type SaveRulesVariables = { values: RuleValues; basedOnVersion: number }

export function useSaveRules() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ values, basedOnVersion }: SaveRulesVariables) =>
      api<RuleSet>('/policies/rules', {
        method: 'PUT',
        body: { values, based_on_version: basedOnVersion },
      }),
    onSettled: () => queryClient.invalidateQueries({ queryKey: rulesKeys.rules }),
  })
}

const PROCESSING_POLL_MS = 3000

export const documentsQuery = queryOptions({
  queryKey: rulesKeys.documents,
  queryFn: () => api<PolicyDocumentView[]>('/policies/documents'),
  refetchInterval: (query) =>
    query.state.data?.some((document) => document.status === 'processing')
      ? PROCESSING_POLL_MS
      : false,
})

export function useApproveDocument() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (documentId: string) =>
      api<PolicyDocumentView>(`/policies/documents/${documentId}/approve`, { method: 'PUT' }),
    onSettled: () => queryClient.invalidateQueries({ queryKey: rulesKeys.documents }),
  })
}

export function useUploadDocument() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (file: File) => apiUpload<PolicyDocumentView>('/policies/documents', file),
    onSettled: () => queryClient.invalidateQueries({ queryKey: rulesKeys.documents }),
  })
}
