import { useQuery } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { t } from '../shared/i18n/t'
import { meQuery } from '../shared/staff/api'
import { Icon } from '../shared/ui/Icon'
import { queueQuery } from './api'
import { turnOf } from './labels'

// After a decision: the next case that waits for this person, so the work goes on.
export function NextCaseLink({ currentId }: { currentId: string }) {
  const viewerRole = useQuery(meQuery).data?.role
  const cases = useQuery(queueQuery).data?.items ?? []
  const next = cases.find(
    (summary) => summary.id !== currentId && turnOf(summary.status, viewerRole) === 'you',
  )
  if (!next) return <p className="text-sm text-steel">{t('done.noNext')}</p>
  return (
    <Link
      to="/luis/cases/$caseId"
      params={{ caseId: next.id }}
      className="press inline-flex min-h-11 items-center justify-center gap-2 rounded-full bg-navy px-6 text-base font-medium text-white hover:bg-navy/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-navy"
    >
      {t('done.next')}
      <span className="truncate font-normal text-white/75">{next.subject}</span>
      <Icon name="chevronRight" size={16} />
    </Link>
  )
}
