import { useQuery } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import { useState } from 'react'
import type {
  AccountTransaction,
  MemberConversationSummary,
  MemberStatusStep,
} from '../shared/api/types'
import { money, shortDay } from '../shared/format'
import { t } from '../shared/i18n/t'
import { Badge } from '../shared/ui/Badge'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { accountQuery, conversationsQuery } from './api'
import { LiveStatus } from './LiveStatus'
import { useAsk } from './ask'

type Filter = 'all' | 'fees' | 'in' | 'out'

const FILTERS: { id: Filter; label: string }[] = [
  { id: 'all', label: t('member.filter.all') },
  { id: 'fees', label: t('member.filter.fees') },
  { id: 'in', label: t('member.filter.in') },
  { id: 'out', label: t('member.filter.out') },
]

const STEP_LABELS: Record<MemberStatusStep, string> = {
  received: t('member.short.received'),
  in_review: t('member.short.inReview'),
  answered: t('member.short.answered'),
}

const isCredit = (entry: AccountTransaction) => Number(entry.amount) > 0

function matches(entry: AccountTransaction, filter: Filter, query: string): boolean {
  if (filter === 'fees' && !entry.refundable_fee) return false
  if (filter === 'in' && !isCredit(entry)) return false
  if (filter === 'out' && isCredit(entry)) return false
  return entry.description.toLowerCase().includes(query.trim().toLowerCase())
}

function byDay(transactions: AccountTransaction[]): [string, AccountTransaction[]][] {
  const days = new Map<string, AccountTransaction[]>()
  for (const transaction of transactions) {
    days.set(transaction.date, [...(days.get(transaction.date) ?? []), transaction])
  }
  return [...days.entries()]
}

function iconFor(entry: AccountTransaction): IconName {
  if (isCredit(entry)) return 'arrowIn'
  return entry.refundable_fee ? 'receipt' : 'arrowOut'
}

export function ActivityPage() {
  const account = useQuery(accountQuery)
  const conversations = useQuery(conversationsQuery)
  const ask = useAsk()
  const [filter, setFilter] = useState<Filter>('all')
  const [query, setQuery] = useState('')
  const [chosenId, setChosenId] = useState<number | null>(null)

  const requestFor = new Map<number, MemberConversationSummary>()
  for (const conversation of conversations.data ?? []) {
    if (conversation.transaction_id) requestFor.set(conversation.transaction_id, conversation)
  }

  const transactions = account.data?.transactions ?? []
  const shown = transactions.filter((entry) => matches(entry, filter, query))
  // One row is always open while rows show. With nothing chosen yet, it is the newest fee that
  // Ana can still dispute; when the filter hides the chosen row, it is the first row shown.
  const selected =
    shown.find((entry) => entry.id === chosenId) ??
    (chosenId === null
      ? (shown.find((entry) => entry.refundable_fee && !requestFor.has(entry.id)) ?? shown[0])
      : shown[0])

  return (
    <article className="overflow-hidden rounded-3xl bg-white">
      <header className="grid gap-5 border-b border-sand px-5 pt-7 pb-6 sm:px-10 sm:pt-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="grid gap-1">
            <h1 className="text-[28px] leading-tight font-semibold tracking-[-0.03em] sm:text-[32px]">
              {t('member.navActivity')}
            </h1>
            {account.data && (
              <p className="text-[15px] text-steel">
                {t('member.accountLine').replace('{last4}', account.data.last4)}
              </p>
            )}
          </div>
          <Button size="sm" onClick={() => ask(null)}>
            <Icon name="message" size={16} />
            {t('member.writeToUs')}
          </Button>
        </div>
        {account.isPending && (
          <div aria-hidden className="h-14 w-56 animate-pulse rounded-xl bg-clay" />
        )}
        {account.data && (
          <div className="grid gap-1">
            <p className="text-[40px] leading-none font-semibold tracking-[-0.05em] tabular-nums sm:text-[48px] sm:tracking-[-0.06em]">
              {money(account.data.available)}
            </p>
            <p className="text-sm text-steel">{t('member.availableNow')}</p>
          </div>
        )}
        <div className="flex flex-wrap items-center gap-3">
          <div
            role="radiogroup"
            aria-label={t('member.filterLabel')}
            className="flex flex-wrap gap-1"
          >
            {FILTERS.map((option) => (
              <button
                key={option.id}
                type="button"
                role="radio"
                aria-checked={filter === option.id}
                onClick={() => setFilter(option.id)}
                className={`press min-h-9 rounded-full px-4 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-navy ${
                  filter === option.id ? 'bg-navy text-white' : 'bg-clay text-navy hover:bg-sand'
                }`}
              >
                {option.label}
              </button>
            ))}
          </div>
          <label className="relative min-w-0 flex-1 basis-56">
            <span className="sr-only">{t('member.search')}</span>
            <Icon
              name="search"
              size={16}
              className="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-steel"
            />
            <input
              id="activity-search"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder={t('member.search')}
              className="min-h-10 w-full rounded-full border border-sand bg-white pr-4 pl-10 text-base placeholder:text-ash hover:border-fog focus:border-navy focus:outline-none"
            />
          </label>
        </div>
      </header>

      <section aria-label={t('member.activity')} className="pb-4">
        {account.isPending && (
          <div aria-hidden className="space-y-3 px-5 py-6 sm:px-10">
            {[0, 1, 2, 3, 4].map((row) => (
              <div key={row} className="h-12 animate-pulse rounded-xl bg-clay" />
            ))}
          </div>
        )}
        {account.isError && (
          <div className="px-5 py-6 sm:px-10">
            <ErrorNotice error={account.error} />
          </div>
        )}
        {account.data && shown.length === 0 && (
          <p className="flex items-center gap-2 px-5 py-8 text-sm text-steel sm:px-10">
            <Icon name="search" size={18} />
            {t('member.noMatch')}
          </p>
        )}
        {byDay(shown).map(([day, entries]) => (
          <div key={day}>
            <h2 className="px-5 pt-5 pb-1.5 text-[13px] font-semibold text-steel sm:px-10">
              {shortDay(day)}
            </h2>
            <ul>
              {entries.map((entry) => {
                const isOpen = entry.id === selected?.id
                return (
                  <li
                    key={entry.id}
                    className={`border-t border-sand first:border-t-0 ${isOpen ? 'bg-clay/70' : ''}`}
                  >
                    <Row
                      entry={entry}
                      isOpen={isOpen}
                      request={requestFor.get(entry.id)}
                      onSelect={() => setChosenId(entry.id)}
                      onDispute={() => ask(entry)}
                    />
                    {isOpen && (
                      <TransactionDetail
                        entry={entry}
                        day={transactions.filter((other) => other.date === entry.date).reverse()}
                        request={requestFor.get(entry.id)}
                        onAsk={ask}
                      />
                    )}
                  </li>
                )
              })}
            </ul>
          </div>
        ))}
      </section>
    </article>
  )
}

type RowProps = {
  entry: AccountTransaction
  isOpen: boolean
  request: MemberConversationSummary | undefined
  onSelect: () => void
  onDispute: () => void
}

function Row({ entry, isOpen, request, onSelect, onDispute }: RowProps) {
  return (
    <div className="flex items-center gap-2 px-3 sm:px-8">
      <button
        type="button"
        onClick={onSelect}
        aria-expanded={isOpen}
        aria-controls={`detail-${entry.id}`}
        className="press flex min-h-16 min-w-0 flex-1 items-center gap-3.5 rounded-2xl px-2 text-left hover:bg-clay/50 focus-visible:outline-2 focus-visible:outline-navy"
      >
        <span
          aria-hidden
          className={`grid size-9 flex-none place-items-center rounded-full ${
            entry.refundable_fee
              ? 'bg-terracotta/10 text-terracotta-deep'
              : isCredit(entry)
                ? 'bg-success/10 text-success'
                : 'bg-clay'
          }`}
        >
          <Icon name={iconFor(entry)} size={17} />
        </span>
        <span className="grid min-w-0 flex-1">
          <span className={`truncate ${isOpen ? 'font-semibold' : 'font-medium'}`}>
            {entry.description}
          </span>
          <span className="text-[13px] text-steel">
            {entry.refundable_fee
              ? request
                ? t('member.fee')
                : t('member.detail.feeYouCan')
              : isCredit(entry)
                ? t('member.filter.in')
                : t('member.filter.out')}
          </span>
        </span>
        <span
          className={`font-semibold whitespace-nowrap tabular-nums ${isCredit(entry) ? 'text-success' : ''}`}
        >
          {isCredit(entry) ? '+' : ''}
          {money(entry.amount)}
        </span>
      </button>
      {entry.refundable_fee && !isOpen && (
        <span className="hidden flex-none sm:block">
          {request ? (
            <Badge tone={request.step === 'answered' ? 'success' : 'neutral'} icon="clock">
              {STEP_LABELS[request.step]}
            </Badge>
          ) : (
            <Button size="sm" onClick={onDispute}>
              <Icon name="undo" size={15} />
              {t('member.dispute')}
            </Button>
          )}
        </span>
      )}
    </div>
  )
}

type DetailProps = {
  entry: AccountTransaction
  // Every transaction of the same day, in the order it posted.
  day: AccountTransaction[]
  request: MemberConversationSummary | undefined
  onAsk: (fee: AccountTransaction | null) => void
}

function TransactionDetail({ entry, day, request, onAsk }: DetailProps) {
  const before = Number(entry.balance_after) - Number(entry.amount)
  const after = Number(entry.balance_after)
  const position = day.findIndex((other) => other.id === entry.id) + 1
  const wentNegative = day.some((other) => Number(other.balance_after) < 0)
  return (
    <section
      id={`detail-${entry.id}`}
      aria-label={entry.description}
      className="fade-in grid gap-5 px-5 pt-1 pb-6 sm:pr-10 sm:pl-[86px]"
    >
      {request && (
        <span className="justify-self-start">
          <Badge tone={request.step === 'answered' ? 'success' : 'neutral'} icon="clock">
            {STEP_LABELS[request.step]}
          </Badge>
        </span>
      )}
      {request && request.step !== 'answered' && <LiveStatus conversationId={request.id} />}

      <dl className="flex flex-wrap gap-x-10 gap-y-3 text-sm">
        <div className="grid gap-0.5">
          <dt className="text-steel">{t('member.detail.order')}</dt>
          <dd className="font-semibold tabular-nums">
            {t('member.detail.orderValue')
              .replace('{n}', String(position))
              .replace('{total}', String(day.length))}
          </dd>
        </div>
        <div className="grid gap-0.5">
          <dt className="text-steel">{t('member.detail.before')}</dt>
          <dd className={`font-semibold tabular-nums ${before < 0 ? 'text-error' : ''}`}>
            {money(String(before))}
          </dd>
        </div>
        <div className="grid gap-0.5">
          <dt className="text-steel">{t('member.detail.after')}</dt>
          <dd className={`font-semibold tabular-nums ${after < 0 ? 'text-error' : ''}`}>
            {money(entry.balance_after)}
          </dd>
        </div>
      </dl>

      {entry.refundable_fee && wentNegative && (
        <p className="flex items-start gap-2 text-sm">
          <Icon name="info" size={16} className="mt-0.5 flex-none" />
          {t('member.detail.belowZero')}
        </p>
      )}

      <div className="grid gap-2">
        <h3 className="text-sm font-semibold">{t('member.detail.thatDay')}</h3>
        <ol className="divide-y divide-sand border-y border-sand text-sm">
          {day.map((other, index) => (
            <li
              key={other.id}
              aria-current={other.id === entry.id ? 'true' : undefined}
              className="grid grid-cols-[20px_minmax(0,1fr)_auto_auto] items-center gap-3 py-2.5"
            >
              <span className="text-steel tabular-nums">{index + 1}</span>
              <span className={`truncate ${other.id === entry.id ? 'font-semibold' : ''}`}>
                {other.description}
              </span>
              <span className={`text-right tabular-nums ${isCredit(other) ? 'text-success' : ''}`}>
                {money(other.amount)}
              </span>
              <span
                className={`w-20 text-right tabular-nums ${Number(other.balance_after) < 0 ? 'text-error' : 'text-steel'}`}
              >
                {money(other.balance_after)}
              </span>
            </li>
          ))}
        </ol>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {entry.refundable_fee && !request && (
          <>
            <Button variant="accent" onClick={() => onAsk(entry)}>
              <Icon name="undo" size={16} />
              {t('member.detail.dispute')}
            </Button>
            <Button onClick={() => onAsk(null)}>
              <Icon name="message" size={16} />
              {t('member.detail.ask')}
            </Button>
          </>
        )}
        {request && (
          <Link
            to="/ana/requests"
            className="press inline-flex min-h-9 items-center gap-2 rounded-full border border-navy px-4 text-sm font-medium hover:bg-navy/5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-navy"
          >
            {t('member.detail.seeRequest')}
            <Icon name="chevronRight" size={15} />
          </Link>
        )}
        {!entry.refundable_fee && (
          <Button size="sm" onClick={() => onAsk(null)}>
            <Icon name="message" size={15} />
            {t('member.detail.askPayment')}
          </Button>
        )}
      </div>
    </section>
  )
}
