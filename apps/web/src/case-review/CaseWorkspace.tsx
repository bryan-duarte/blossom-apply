import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { Link, Outlet, useNavigate, useParams } from '@tanstack/react-router'
import { useEffect, useRef, useState } from 'react'
import type { CaseSummary } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon } from '../shared/ui/Icon'
import { queueListQuery, queueQuery } from './api'
import { money, STATUS_LABELS, waitingFor } from './labels'
import {
  countInView,
  filterCases,
  RISK_FILTERS,
  VIEWS,
  type QueueSearch,
  type QueueView,
} from './search'

type Props = { search: QueueSearch; onSearch: (next: Partial<QueueSearch>) => void }

const NO_CASES: CaseSummary[] = []

export function CaseWorkspace({ search, onSearch }: Props) {
  return (
    <div className="xl:grid xl:h-full xl:grid-cols-[340px_minmax(0,1fr)]">
      <CaseList search={search} onSearch={onSearch} />
      <section aria-label="Case" className="min-h-0 xl:overflow-hidden">
        <Outlet />
      </section>
    </div>
  )
}

// The case with the newest message: the one to show when nothing is chosen.
function newestCase(cases: CaseSummary[]): CaseSummary | null {
  return cases.reduce<CaseSummary | null>(
    (newest, summary) =>
      !newest || Date.parse(summary.waiting_since) > Date.parse(newest.waiting_since)
        ? summary
        : newest,
    null,
  )
}

function CaseList({ search, onSearch: update }: Props) {
  const [includeResolved, setIncludeResolved] = useState(false)
  const queue = useInfiniteQuery(queueListQuery(includeResolved))
  const counts = useQuery(queueQuery).data?.counts
  const params = useParams({ strict: false }) as { caseId?: string }
  const navigate = useNavigate()
  const view = search.view ?? 'open'
  const title = VIEWS.find((entry) => entry.view === view)?.label
  const loaded = queue.data?.pages.flatMap((page) => page.items) ?? NO_CASES
  const cases = filterCases(loaded, search)
  const newest = newestCase(cases)

  // When the list has cases, one is always open: the newest, unless the person chose one.
  // A change of view, risk or search moves to the newest case if the open one left the list.
  const filterKey = `${view}|${search.risk ?? ''}|${search.q ?? ''}|${includeResolved}`
  const lastFilterKey = useRef(filterKey)
  const selectedInList = cases.some((summary) => summary.id === params.caseId)
  useEffect(() => {
    if (!newest) return
    const filtersChanged = lastFilterKey.current !== filterKey
    lastFilterKey.current = filterKey
    if (params.caseId && (selectedInList || !filtersChanged)) return
    void navigate({
      to: '/luis/cases/$caseId',
      params: { caseId: newest.id },
      search: (previous: QueueSearch) => previous,
      replace: true,
    })
  }, [newest, filterKey, params.caseId, selectedInList, navigate])

  return (
    <section
      aria-label={title}
      className="border-sand max-xl:max-h-[50vh] max-xl:overflow-auto max-xl:border-b xl:h-full xl:overflow-auto xl:border-r"
    >
      <div className="sticky top-0 z-10 grid gap-3 border-b border-sand bg-white px-4 pt-5 pb-3">
        <div className="flex items-center justify-between gap-3">
          <h1 className="text-xl font-semibold tracking-[-0.03em]">{title}</h1>
          {queue.data && (
            <span
              aria-label={t('queue.count').replace('{count}', String(cases.length))}
              className="text-[13px] font-semibold text-steel tabular-nums"
            >
              {cases.length}
            </span>
          )}
        </div>
        <div className="grid gap-2">
          <label className="relative block">
            <span className="sr-only">{t('queue.search')}</span>
            <Icon
              name="search"
              size={16}
              className="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-steel"
            />
            <input
              type="search"
              value={search.q ?? ''}
              placeholder={t('queue.searchHint')}
              onChange={(event) => update({ q: event.target.value || undefined })}
              className="min-h-10 w-full rounded-full border border-sand bg-white pr-3 pl-10 text-[15px] placeholder:text-ash hover:border-fog focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy"
            />
          </label>
          <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
            <label className="flex items-center gap-2 text-[13px] font-medium text-steel">
              {t('queue.view')}
              <select
                value={view}
                onChange={(event) => update({ view: event.target.value as QueueView })}
                className="min-h-9 rounded-full border border-sand bg-white px-3 text-[14px] font-medium text-navy hover:border-fog focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy"
              >
                {VIEWS.map((entry) => (
                  <option key={entry.view} value={entry.view}>
                    {counts
                      ? t('queue.viewOption')
                          .replace('{label}', entry.label)
                          .replace('{count}', String(countInView(counts, entry.view)))
                      : entry.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex min-h-8 items-center gap-2 text-[13px] font-medium text-steel">
              <input
                type="checkbox"
                checked={includeResolved}
                onChange={(event) => setIncludeResolved(event.target.checked)}
                className="size-4 accent-navy"
              />
              {t('queue.showResolved')}
            </label>
          </div>
        </div>
        <div
          role="group"
          aria-label={t('queue.risk')}
          className="-mx-1 flex gap-0.5 overflow-x-auto"
        >
          {RISK_FILTERS.map(({ risk, label }) => {
            const pressed = (search.risk ?? 'all') === risk
            return (
              <button
                key={risk}
                type="button"
                aria-pressed={pressed}
                onClick={() => update({ risk: risk === 'all' ? undefined : risk })}
                className={`press min-h-8 rounded-full px-2.5 text-[13px] font-medium whitespace-nowrap focus-visible:outline-2 focus-visible:outline-navy ${
                  pressed ? 'bg-navy text-white' : 'text-steel hover:bg-clay hover:text-navy'
                }`}
              >
                {label}
              </button>
            )
          })}
        </div>
      </div>
      <div>
        {queue.isPending &&
          [0, 1, 2, 3].map((row) => (
            <div key={row} aria-hidden className="grid gap-2 border-b border-sand px-4 py-4">
              <div className="h-4 w-2/3 animate-pulse rounded-lg bg-clay" />
              <div className="h-3 w-1/2 animate-pulse rounded-lg bg-clay" />
            </div>
          ))}
        {queue.isError && (
          <div className="p-4">
            <ErrorNotice error={queue.error} />
          </div>
        )}
        {queue.data && cases.length === 0 && (
          <div className="grid justify-items-center gap-2 px-6 py-12 text-center">
            <Icon name="inbox" size={22} className="text-steel" />
            <p className="text-sm text-steel">{t('queue.empty')}</p>
          </div>
        )}
        <ul>
          {cases.map((summary) => (
            <li key={summary.id}>
              <CaseRow summary={summary} selected={summary.id === params.caseId} />
            </li>
          ))}
        </ul>
        {queue.hasNextPage && (
          <div className="p-4">
            <Button
              className="w-full"
              pending={queue.isFetchingNextPage}
              onClick={() => void queue.fetchNextPage()}
            >
              {t('queue.loadMore')}
            </Button>
          </div>
        )}
      </div>
    </section>
  )
}

function CaseRow({ summary, selected }: { summary: CaseSummary; selected: boolean }) {
  const amount = Number(summary.amount_in_question ?? 0)
  const row = useRef<HTMLAnchorElement>(null)
  // The open case can be far down the list, as when the newest one opens by itself.
  useEffect(() => {
    if (selected) row.current?.scrollIntoView({ block: 'nearest' })
  }, [selected])
  return (
    <Link
      ref={row}
      to="/luis/cases/$caseId"
      params={{ caseId: summary.id }}
      search={(previous: QueueSearch) => previous}
      aria-current={selected || undefined}
      className={`grid gap-1 border-b border-sand px-4 py-3.5 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-navy ${
        selected ? 'bg-clay' : 'hover:bg-clay/50'
      }`}
    >
      <span className="flex items-baseline justify-between gap-3">
        <span className="truncate font-semibold tracking-[-0.01em]">{summary.subject}</span>
        {amount > 0 && (
          <span className="flex-none font-semibold tabular-nums">
            {money(summary.amount_in_question ?? '0')}
          </span>
        )}
      </span>
      <span className="flex flex-wrap items-center gap-x-1.5 text-[13px] text-steel">
        <span>{summary.member_label}</span>
        <span aria-hidden>·</span>
        <span className="tabular-nums">{waitingFor(summary.waiting_since)}</span>
        <span aria-hidden>·</span>
        <span className="text-graphite">{STATUS_LABELS[summary.status]}</span>
        {summary.risk_level === 'high' && (
          <span className="flex items-center gap-1 font-medium text-error">
            <Icon name="alert" size={13} />
            {t('risk.high')}
          </span>
        )}
      </span>
    </Link>
  )
}
