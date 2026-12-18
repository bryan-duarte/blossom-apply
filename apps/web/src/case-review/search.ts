import type { CaseSummary, RiskLevel } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { GROUP_OF_STATUS, type QueueGroup } from './labels'

export type QueueView = 'open' | QueueGroup
export type RiskFilter = 'all' | RiskLevel
export type QueueSearch = { view?: QueueView; risk?: RiskFilter; q?: string }

export const VIEWS: { view: QueueView; label: string }[] = [
  { view: 'open', label: t('view.open') },
  { view: 'decide', label: t('view.decide') },
  { view: 'supervisor', label: t('view.supervisor') },
  { view: 'person', label: t('view.person') },
  { view: 'working', label: t('view.working') },
  { view: 'done', label: t('view.done') },
]

export const RISK_FILTERS: { risk: RiskFilter; label: string }[] = [
  { risk: 'all', label: t('risk.all') },
  { risk: 'low', label: t('risk.low') },
  { risk: 'review', label: t('risk.review') },
  { risk: 'high', label: t('risk.high') },
]

const VIEW_NAMES = new Set<string>(VIEWS.map((entry) => entry.view))
const RISK_NAMES = new Set<string>(RISK_FILTERS.map((entry) => entry.risk))

export function validateQueueSearch(search: Record<string, unknown>): QueueSearch {
  const { view, risk, q } = search
  return {
    view: typeof view === 'string' && VIEW_NAMES.has(view) ? (view as QueueView) : undefined,
    risk: typeof risk === 'string' && RISK_NAMES.has(risk) ? (risk as RiskFilter) : undefined,
    q: typeof q === 'string' && q.length > 0 ? q : undefined,
  }
}

export function inView(summary: CaseSummary, view: QueueView): boolean {
  const group = GROUP_OF_STATUS[summary.status]
  if (group === null) return false
  return view === 'open' ? group !== 'done' : group === view
}

export function filterCases(cases: CaseSummary[], search: QueueSearch): CaseSummary[] {
  const query = search.q?.trim().toLowerCase() ?? ''
  return cases.filter(
    (summary) =>
      inView(summary, search.view ?? 'open') &&
      (!search.risk || search.risk === 'all' || summary.risk_level === search.risk) &&
      (!query || `${summary.subject} ${summary.member_label}`.toLowerCase().includes(query)),
  )
}
