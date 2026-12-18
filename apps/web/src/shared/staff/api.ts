import { queryOptions, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../api/http'
import type { StaffMember, StaffRole } from '../api/types'

export const staffKeys = {
  me: ['staff', 'me'] as const,
  all: ['staff', 'all'] as const,
}

// The API reads each staff role from the database, so the screens ask for it too.
export const meQuery = queryOptions({
  queryKey: staffKeys.me,
  queryFn: () => api<StaffMember>('/staff/me'),
  retry: false,
})

export const staffQuery = queryOptions({
  queryKey: staffKeys.all,
  queryFn: () => api<StaffMember[]>('/staff'),
})

export type ChangeRoleVariables = { staffId: string; role: StaffRole }

export function useChangeRole() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ staffId, role }: ChangeRoleVariables) =>
      api<StaffMember>(`/staff/${staffId}/role`, { method: 'PUT', body: { role } }),
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['staff'] }),
  })
}

export const isAdmin = (member: StaffMember | undefined) => member?.role === 'supervisor'
