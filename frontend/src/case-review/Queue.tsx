import { useQuery } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { useActor } from '../shared/actor/context'
import type { CaseSummary } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { queueQuery } from './api'
import {
  GROUP_LABELS,
  GROUP_OF_STATUS,
  money,
  STATUS_LABELS,
  waitingFor,
  type QueueGroup,
} from './labels'

const LUIS_ORDER: QueueGroup[] = ['decide', 'supervisor', 'person', 'working', 'done']
const SUPERVISOR_ORDER: QueueGroup[] = ['supervisor', 'decide', 'person', 'working', 'done']

function groupCases(cases: CaseSummary[]): Map<QueueGroup, CaseSummary[]> {
  const groups = new Map<QueueGroup, CaseSummary[]>()
  for (const summary of cases) {
    const group = GROUP_OF_STATUS[summary.status]
    if (group) groups.set(group, [...(groups.get(group) ?? []), summary])
  }
  return groups
}

export function Queue() {
  const queue = useQuery(queueQuery)
  const { actor } = useActor()
  const order = actor.role === 'supervisor' ? SUPERVISOR_ORDER : LUIS_ORDER

  return (
    <section className="space-y-8">
      <h1 className="text-2xl font-semibold">{t('review.title')}</h1>
      {queue.isPending && (
        <div aria-hidden className="space-y-2">
          {[0, 1, 2].map((row) => (
            <div key={row} className="h-14 animate-pulse rounded-lg bg-navy/5" />
          ))}
        </div>
      )}
      {queue.isError && <ErrorNotice error={queue.error} />}
      {queue.data?.length === 0 && <p className="text-navy/60">{t('queue.empty')}</p>}
      {queue.data && <QueueGroups groups={groupCases(queue.data)} order={order} />}
    </section>
  )
}

type GroupsProps = { groups: Map<QueueGroup, CaseSummary[]>; order: QueueGroup[] }

function QueueGroups({ groups, order }: GroupsProps) {
  return order
    .filter((group) => groups.has(group))
    .map((group) => (
      <div key={group} className="space-y-2">
        <h2 className="text-sm font-medium text-navy/60">
          {GROUP_LABELS[group]} · {groups.get(group)?.length}
        </h2>
        <ul className="divide-y divide-navy/10 overflow-hidden rounded-lg border border-navy/10 bg-white">
          {groups.get(group)?.map((summary) => (
            <li key={summary.id}>
              <Link
                to="/luis/cases/$caseId"
                params={{ caseId: summary.id }}
                className="press flex items-center justify-between gap-4 px-4 py-3 hover:bg-clay/60 focus-visible:outline-2 focus-visible:outline-navy"
              >
                <span>
                  <span className="block font-medium">{summary.subject}</span>
                  <span className="block text-sm text-navy/60">
                    {summary.member_label} · {STATUS_LABELS[summary.status]}
                  </span>
                </span>
                <span className="flex items-center gap-6 text-sm">
                  {summary.amount_in_question && (
                    <span className="font-medium">{money(summary.amount_in_question)}</span>
                  )}
                  <span className="w-16 text-right text-navy/60">
                    {waitingFor(summary.waiting_since)}
                  </span>
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    ))
}
