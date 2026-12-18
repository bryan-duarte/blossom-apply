import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { t } from '../shared/i18n/t'
import { isAdmin, meQuery } from '../shared/staff/api'

// The API refuses admin actions too. This only hides pages that would fail.
export function AdminOnly({ children }: { children: ReactNode }) {
  const me = useQuery(meQuery)
  if (me.isPending) return null
  if (!isAdmin(me.data)) {
    return <p className="p-8 text-steel">{t('console.adminOnly')}</p>
  }
  return children
}
