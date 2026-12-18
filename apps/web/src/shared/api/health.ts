import { queryOptions } from '@tanstack/react-query'
import { getJson } from './http'

export const healthQuery = queryOptions({
  queryKey: ['health'],
  queryFn: () => getJson<{ status: string }>('/health'),
  refetchInterval: 30_000,
})
