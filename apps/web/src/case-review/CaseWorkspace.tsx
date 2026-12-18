import { useQuery } from '@tanstack/react-query'
import { Link, Outlet, useParams } from '@tanstack/react-router'
import type { CaseSummary } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Badge } from '../shared/ui/Badge'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon } from '../shared/ui/Icon'
import { queueQuery } from './api'
import { money, STATUS_LABELS, STATUS_TONES, waitingFor } from './labels'
import { filterCases, RISK_FILTERS, VIEWS, type QueueSearch } from './search'

type Props = { search: QueueSearch; onSearch: (next: Partial<QueueSearch>) => void }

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
  const queue = useQuery(queueQuery)
  const params = useParams({ strict: false }) as { caseId?: string }
  const title = VIEWS.find((entry) => entry.view === (search.view ?? 'open'))?.label
  const cases = queue.data ? filterCases(queue.data, search) : []

  return (
    <section
      aria-label={title}
      className="max-xl:max-h-[50vh] max-xl:overflow-auto xl:h-full xl:overflow-auto"
    >
      <div className="sticky top-0 z-10 grid gap-3 bg-clay px-4 pt-5 pb-3">
        <h1 className="text-xl font-semibold tracking-[-0.03em]">{title}</h1>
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
            className="min-h-11 w-full rounded-xl border border-fog bg-white pr-3 pl-10 text-base focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy"
          />
        </label>
        <div role="group" aria-label={t('queue.risk')} className="flex flex-wrap gap-1.5">
          {RISK_FILTERS.map(({ risk, label }) => {
            const pressed = (search.risk ?? 'all') === risk
            return (
              <button
                key={risk}
                type="button"
                aria-pressed={pressed}
                onClick={() => update({ risk: risk === 'all' ? undefined : risk })}
                className={`press min-h-8 rounded-full border px-3 text-[13px] font-medium focus-visible:outline-2 focus-visible:outline-navy ${
                  pressed
                    ? 'border-navy bg-navy text-white'
                    : 'border-sand bg-white hover:border-fog'
                }`}
              >
                {label}
              </button>
            )
          })}
        </div>
      </div>
      <div className="space-y-2 px-4 pb-4">
        {queue.isPending &&
          [0, 1, 2].map((row) => (
            <div key={row} aria-hidden className="h-24 animate-pulse rounded-[20px] bg-white/70" />
          ))}
        {queue.isError && <ErrorNotice error={queue.error} />}
        {queue.data && cases.length === 0 && (
          <p className="rounded-[20px] border border-dashed border-fog px-4 py-8 text-center text-sm text-steel">
            {t('queue.empty')}
          </p>
        )}
        {cases.map((summary) => (
          <CaseRow key={summary.id} summary={summary} selected={summary.id === params.caseId} />
        ))}
      </div>
    </section>
  )
}

function CaseRow({ summary, selected }: { summary: CaseSummary; selected: boolean }) {
  return (
    <Link
      to="/luis/cases/$caseId"
      params={{ caseId: summary.id }}
      search={(previous: QueueSearch) => previous}
      aria-current={selected || undefined}
      className={`press grid gap-1.5 rounded-[20px] border bg-white p-4 focus-visible:outline-2 focus-visible:outline-navy ${
        selected ? 'border-2 border-navy p-[15px]' : 'border-sand hover:border-fog'
      }`}
    >
      <span className="flex items-baseline justify-between gap-3">
        <span className="truncate font-semibold">{summary.subject}</span>
        <span className="flex-none text-[13px] text-steel">
          {waitingFor(summary.waiting_since)}
        </span>
      </span>
      <span className="text-sm text-steel">{summary.member_label}</span>
      <span className="flex flex-wrap items-center gap-1.5">
        <Badge tone={STATUS_TONES[summary.status]}>{STATUS_LABELS[summary.status]}</Badge>
        {summary.risk_level === 'high' && <Badge tone="error">{t('risk.high')}</Badge>}
        {summary.amount_in_question && (
          <span className="ml-auto text-sm font-semibold tabular-nums">
            {money(summary.amount_in_question)}
          </span>
        )}
      </span>
    </Link>
  )
}
