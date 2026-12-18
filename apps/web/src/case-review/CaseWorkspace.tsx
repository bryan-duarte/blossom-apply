import { useInfiniteQuery } from '@tanstack/react-query'
import { Link, Outlet, useParams } from '@tanstack/react-router'
import { useState } from 'react'
import type { CaseSummary } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Badge } from '../shared/ui/Badge'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon } from '../shared/ui/Icon'
import { queueListQuery } from './api'
import { money, STATUS_LABELS, STATUS_TONES, waitingFor } from './labels'
import { filterCases, RISK_FILTERS, VIEWS, type QueueSearch } from './search'

type Props = { search: QueueSearch; onSearch: (next: Partial<QueueSearch>) => void }

const NO_CASES: CaseSummary[] = []

export function CaseWorkspace({ search, onSearch }: Props) {
  return (
    <div className="xl:grid xl:h-full xl:grid-cols-[360px_minmax(0,1fr)]">
      <CaseList search={search} onSearch={onSearch} />
      <section aria-label="Case" className="min-h-0 xl:overflow-auto">
        <Outlet />
      </section>
    </div>
  )
}

function CaseList({ search, onSearch: update }: Props) {
  const [includeResolved, setIncludeResolved] = useState(false)
  const queue = useInfiniteQuery(queueListQuery(includeResolved))
  const params = useParams({ strict: false }) as { caseId?: string }
  const title = VIEWS.find((entry) => entry.view === (search.view ?? 'open'))?.label
  const loaded = queue.data?.pages.flatMap((page) => page.items) ?? NO_CASES
  const cases = filterCases(loaded, search)

  return (
    <section
      aria-label={title}
      className="max-xl:max-h-[50vh] max-xl:overflow-auto xl:h-full xl:overflow-auto"
    >
      <div className="sticky top-0 z-10 grid gap-3 bg-clay px-4 pt-5 pb-3">
        <div className="flex items-center justify-between gap-3">
          <h1 className="text-xl font-semibold tracking-[-0.03em]">{title}</h1>
          {queue.data && (
            <span
              aria-label={t('queue.count').replace('{count}', String(cases.length))}
              className="min-w-7 rounded-full bg-white px-2 text-center text-[13px] leading-6 font-semibold tabular-nums"
            >
              {cases.length}
            </span>
          )}
        </div>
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
            className="min-h-11 w-full rounded-xl border border-sand bg-white pr-3 pl-10 text-[15px] placeholder:text-ash hover:border-fog focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy"
          />
        </label>
        <div
          role="group"
          aria-label={t('queue.risk')}
          className="flex gap-0.5 overflow-x-auto rounded-full border border-sand bg-white p-1"
        >
          {RISK_FILTERS.map(({ risk, label }) => {
            const pressed = (search.risk ?? 'all') === risk
            return (
              <button
                key={risk}
                type="button"
                aria-pressed={pressed}
                onClick={() => update({ risk: risk === 'all' ? undefined : risk })}
                className={`press min-h-8 flex-1 rounded-full px-2.5 text-[13px] font-medium whitespace-nowrap focus-visible:outline-2 focus-visible:outline-navy ${
                  pressed ? 'bg-navy text-white' : 'text-steel hover:bg-clay hover:text-navy'
                }`}
              >
                {label}
              </button>
            )
          })}
        </div>
        <label className="flex min-h-8 items-center gap-2 px-1 text-[13px] font-medium text-steel">
          <input
            type="checkbox"
            checked={includeResolved}
            onChange={(event) => setIncludeResolved(event.target.checked)}
            className="size-4 accent-navy"
          />
          {t('queue.showResolved')}
        </label>
      </div>
      <div className="space-y-2 px-4 pb-4">
        {queue.isPending &&
          [0, 1, 2].map((row) => (
            <div key={row} aria-hidden className="h-24 animate-pulse rounded-[20px] bg-white/70" />
          ))}
        {queue.isError && <ErrorNotice error={queue.error} />}
        {queue.data && cases.length === 0 && (
          <div className="grid justify-items-center gap-2 rounded-[20px] border border-dashed border-fog px-6 py-10 text-center">
            <Icon name="inbox" size={22} className="text-steel" />
            <p className="text-sm text-steel">{t('queue.empty')}</p>
          </div>
        )}
        {cases.map((summary) => (
          <CaseRow key={summary.id} summary={summary} selected={summary.id === params.caseId} />
        ))}
        {queue.hasNextPage && (
          <Button
            className="w-full"
            pending={queue.isFetchingNextPage}
            onClick={() => void queue.fetchNextPage()}
          >
            {t('queue.loadMore')}
          </Button>
        )}
      </div>
    </section>
  )
}

function CaseRow({ summary, selected }: { summary: CaseSummary; selected: boolean }) {
  const amount = Number(summary.amount_in_question ?? 0)
  return (
    <Link
      to="/luis/cases/$caseId"
      params={{ caseId: summary.id }}
      search={(previous: QueueSearch) => previous}
      aria-current={selected || undefined}
      className={`press grid gap-2 rounded-[20px] border bg-white px-4 py-3.5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-navy ${
        selected ? 'border-navy ring-1 ring-navy' : 'border-sand hover:border-fog'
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
      <span className="flex items-center gap-3 text-[13px] text-steel">
        <span className="flex min-w-0 items-center gap-1.5">
          <Icon name="card" size={14} />
          <span className="truncate">{summary.member_label}</span>
        </span>
        <span className="flex flex-none items-center gap-1.5">
          <Icon name="clock" size={14} />
          <span className="tabular-nums">{waitingFor(summary.waiting_since)}</span>
        </span>
      </span>
      <span className="flex flex-wrap items-center gap-1.5">
        <Badge tone={STATUS_TONES[summary.status]}>{STATUS_LABELS[summary.status]}</Badge>
        {summary.risk_level === 'high' && (
          <Badge tone="error" icon="alert">
            {t('risk.high')}
          </Badge>
        )}
      </span>
    </Link>
  )
}
