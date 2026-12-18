import { queryOptions } from '@tanstack/react-query'
import { api } from '../shared/api/http'
import type { ModelComparison } from '../shared/api/types'

const HISTORY_SIZE = 10

export const modelComparisonsQuery = queryOptions({
  queryKey: ['advanced', 'model-comparisons'] as const,
  queryFn: () => api<ModelComparison[]>(`/advanced/model-comparisons?limit=${HISTORY_SIZE}`),
})
