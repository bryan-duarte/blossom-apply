import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { Link, Outlet, useNavigate, useParams } from '@tanstack/react-router'
import { useEffect, useRef, useState } from 'react'
import type { CaseSummary } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { meQuery } from '../shared/staff/api'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon } from '../shared/ui/Icon'
import { queueListQuery, queueQuery } from './api'
import {
  GROUP_OF_STATUS,
  groupOrder,
  groupTitle,
  money,
  statusLabel,
  turnOf,
  waitingFor,
  type QueueGroup,
  type Turn,
} from './labels'
import {
  countInView,
  filterCases,
  RISK_FILTERS,
  VIEWS,
  type QueueSearch,
  type QueueView,
} from './search'
import { useArrivals, type Arrivals } from './useArrivals'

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
  const viewerRole = useQuery(meQuery).data?.role
  const arrivals = useArrivals(queue.data, String(includeResolved), loaded)
  const arrived = loaded.find(
    (summary) => summary.id === arrivals.fresh[0] && summary.id !== params.caseId,
  )
  const groups = groupOrder(viewerRole)
    .map((group) => ({
      group,
      items: cases.filter((summary) => GROUP_OF_STATUS[summary.status] === group),
    }))
    .filter((entry) => entry.items.length > 0)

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
        {arrived && (
          <ArrivalNotice
            summary={arrived}
            search={search}
            onOpen={() => arrivals.seen(arrived.id)}
          />
        )}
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
        {groups.map(({ group, items }) => (
          <CaseGroup
            key={group}
            group={group}
            items={items}
            viewerRole={viewerRole}
            selectedId={params.caseId}
            arrivals={arrivals}
          />
        ))}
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

type CaseGroupProps = {
  group: QueueGroup
  items: CaseSummary[]
  viewerRole: string | undefined
  selectedId: string | undefined
  arrivals: Arrivals
}

// One group of the list, named for whose turn it is, so the order of work is plain.
function CaseGroup({ group, items, viewerRole, selectedId, arrivals }: CaseGroupProps) {
  const turn = turnOf(items[0].status, viewerRole)
  const titleId = `queue-group-${group}`
  return (
    <section aria-labelledby={titleId}>
      <h2
        id={titleId}
        className="flex items-center justify-between gap-3 border-b border-sand bg-clay/40 px-4 pt-3.5 pb-2"
      >
        <span
          className={`flex items-center gap-2 text-[12px] font-bold tracking-[0.04em] uppercase ${GROUP_TEXT[turn]}`}
        >
          <span aria-hidden className={`size-2 rounded-full ${GROUP_DOT[turn]}`} />
          {groupTitle(group, viewerRole)}
        </span>
        <span className="text-[13px] font-semibold text-steel tabular-nums">{items.length}</span>
      </h2>
      <ul>
        {items.map((summary) => {
          const changes = arrivals.changes[summary.id] ?? 0
          return (
            <li key={summary.id}>
              <CaseRow
                key={changes}
                summary={summary}
                turn={turnOf(summary.status, viewerRole)}
                label={statusLabel(summary.status, viewerRole)}
                selected={summary.id === selectedId}
                isNew={arrivals.fresh.includes(summary.id)}
                changed={changes > 0}
                onOpen={() => arrivals.seen(summary.id)}
              />
            </li>
          )
        })}
      </ul>
    </section>
  )
}

const GROUP_TEXT: Record<Turn, string> = {
  you: 'text-navy',
  working: 'text-navy',
  waiting: 'text-steel',
  person: 'text-steel',
  done: 'text-steel',
}

const GROUP_DOT: Record<Turn, string> = {
  you: 'bg-terracotta',
  working: 'bg-navy animate-pulse',
  waiting: 'hidden',
  person: 'hidden',
  done: 'hidden',
}

// Only a turn that matters now gets a chip; the rest is plain text.
const CHIP: Record<Turn, string> = {
  you: 'font-semibold text-navy',
  working: 'rounded-full border border-navy px-2 font-semibold text-navy',
  waiting: 'text-graphite',
  person: 'text-graphite',
  done: 'text-graphite',
}

type ArrivalNoticeProps = { summary: CaseSummary; search: QueueSearch; onOpen: () => void }

// A case that came in while the list was open. The list does not move under the cursor.
function ArrivalNotice({ summary, search, onOpen }: ArrivalNoticeProps) {
  return (
    <div
      role="status"
      className="slide-up flex items-center gap-3 rounded-2xl bg-navy px-3.5 py-2.5 text-white"
    >
      <span aria-hidden className="size-2 flex-none animate-pulse rounded-full bg-white/70" />
      <span className="grid min-w-0 flex-1 text-sm leading-snug">
        <span className="truncate font-semibold">
          {t('queue.arrived').replace('{subject}', summary.subject)}
        </span>
        <span className="text-white/75">{t('queue.arrivedHint')}</span>
      </span>
      <Link
        to="/luis/cases/$caseId"
        params={{ caseId: summary.id }}
        search={search}
        onClick={onOpen}
        className="press flex min-h-9 flex-none items-center rounded-full bg-white px-4 text-sm font-semibold text-navy hover:bg-white/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
      >
        {t('queue.open')}
      </Link>
    </div>
  )
}

type CaseRowProps = {
  summary: CaseSummary
  turn: Turn
  label: string
  selected: boolean
  isNew: boolean
  changed: boolean
  onOpen: () => void
}

function CaseRow({ summary, turn, label, selected, isNew, changed, onOpen }: CaseRowProps) {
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
      onClick={onOpen}
      aria-current={selected || undefined}
      className={`grid gap-1.5 border-b border-sand px-4 py-3.5 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-navy ${
        selected ? 'bg-clay' : 'hover:bg-clay/50'
      } ${changed || isNew ? 'flash' : ''}`}
    >
      <span className="flex items-baseline justify-between gap-3">
        <span className="flex min-w-0 items-center gap-2">
          <span className="truncate font-semibold tracking-[-0.01em]">{summary.subject}</span>
          {isNew && (
            <span className="flex-none rounded-full bg-navy px-2 text-[11px] leading-5 font-semibold text-white">
              {t('queue.new')}
            </span>
          )}
        </span>
        {amount > 0 && (
          <span className="flex-none font-semibold tabular-nums">
            {money(summary.amount_in_question ?? '0')}
          </span>
        )}
      </span>
      <span className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[13px] text-steel">
        <span className={`inline-flex items-center gap-1.5 text-xs leading-5 ${CHIP[turn]}`}>
          {turn === 'working' && (
            <span aria-hidden className="size-1.5 animate-pulse rounded-full bg-navy" />
          )}
          {label}
        </span>
        <span>{summary.member_label}</span>
        <span aria-hidden>·</span>
        <span className="tabular-nums">{waitingFor(summary.waiting_since)}</span>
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
