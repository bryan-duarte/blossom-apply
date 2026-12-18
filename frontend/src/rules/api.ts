import { queryOptions, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../shared/api/http'
import type { RuleSet, RuleSetsView, RuleValues } from '../shared/api/types'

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
