import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import type {
  AccountTransaction,
  MemberConversationSummary,
  MemberStatusStep,
} from '../shared/api/types'
import { money, shortDay } from '../shared/format'
import { t } from '../shared/i18n/t'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { Illustration } from '../shared/ui/Illustration'
import { accountQuery, conversationsQuery } from './api'
import { useAsk } from './ask'
import { LiveStatus } from './LiveStatus'
import { Thread } from './Thread'

const STEPS: MemberStatusStep[] = ['received', 'in_review', 'answered']

const STEP_TEXT: Record<MemberStatusStep, { short: string; long: string; icon: IconName }> = {
  received: { short: t('member.short.received'), long: t('member.step.received'), icon: 'inbox' },
  in_review: { short: t('member.short.inReview'), long: t('member.step.inReview'), icon: 'clock' },
  answered: { short: t('member.short.answered'), long: t('member.step.answered'), icon: 'check' },
}

const SENT = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' })

type Tab = 'open' | 'answered'

const newestFirst = (a: MemberConversationSummary, b: MemberConversationSummary) =>
  b.created_at.localeCompare(a.created_at)

export function RequestsPage() {
  const conversations = useQuery(conversationsQuery)
  const account = useQuery(accountQuery)
  const ask = useAsk()
  const [tab, setTab] = useState<Tab>('open')
  const [chosenId, setChosenId] = useState<number | null>(null)

  const all = [...(conversations.data ?? [])].sort(newestFirst)
  const open = all.filter((item) => item.step !== 'answered')
  const answered = all.filter((item) => item.step === 'answered')
  const shown = tab === 'open' ? open : answered
  // One request is always open while the tab lists any: the chosen one, else the newest.
  const selected = shown.find((item) => item.id === chosenId) ?? shown[0]
  const transactions = account.data?.transactions ?? []
  const asked = new Set(all.map((item) => item.transaction_id))
  const feesLeft = transactions.filter((entry) => entry.refundable_fee && !asked.has(entry.id))

  const tabs: { id: Tab; label: string; count: number }[] = [
    { id: 'open', label: t('member.tab.open'), count: open.length },
    { id: 'answered', label: t('member.tab.answered'), count: answered.length },
  ]

  return (
    <article className="overflow-hidden rounded-3xl bg-white">
      <header className="grid gap-5 px-5 pt-7 pb-5 sm:px-10 sm:pt-8">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="grid gap-1">
            <h1 className="text-[28px] leading-tight font-semibold tracking-[-0.03em] sm:text-[32px]">
              {t('member.requests')}
            </h1>
            {conversations.data && (
              <p className="text-[15px] text-steel">
                {t('member.requestsLead')
                  .replace('{open}', String(open.length))
                  .replace('{answered}', String(answered.length))}
                {' · '}
                {t('member.answerTime')}
              </p>
            )}
          </div>
          <Button size="sm" onClick={() => ask(null)}>
            <Icon name="message" size={16} />
            {t('member.writeToUs')}
          </Button>
        </div>
        <div role="tablist" aria-label={t('member.requests')} className="flex gap-1">
          {tabs.map((item) => (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={tab === item.id}
              onClick={() => setTab(item.id)}
              className={`press flex min-h-9 items-center gap-2 rounded-full px-4 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-navy ${
                tab === item.id ? 'bg-navy text-white' : 'bg-clay text-navy hover:bg-sand'
              }`}
            >
              {item.label}
              <span className="tabular-nums">{item.count}</span>
            </button>
          ))}
        </div>
      </header>

      <section aria-label={tab === 'open' ? t('member.tab.open') : t('member.tab.answered')}>
        {conversations.isPending && (
          <div aria-hidden className="mx-5 mb-6 h-40 animate-pulse rounded-2xl bg-clay sm:mx-10" />
        )}
        {conversations.isError && (
          <div className="px-5 pb-6 sm:px-10">
            <ErrorNotice error={conversations.error} />
          </div>
        )}
        {conversations.data && shown.length === 0 && (
          <div className="grid justify-items-center gap-3 border-t border-sand px-5 py-10 text-center sm:px-10">
            <Illustration name="empty-tray" size="md" />
            <p className="max-w-sm text-sm text-steel">
              {tab === 'open' ? t('member.noOpen') : t('member.noAnswered')}
            </p>
          </div>
        )}
        <ul>
          {shown.map((conversation) => (
            <li key={conversation.id} className="border-t border-sand">
              <RequestItem
                conversation={conversation}
                fee={transactions.find((entry) => entry.id === conversation.transaction_id)}
                isOpen={conversation.id === selected?.id}
                onSelect={() => setChosenId(conversation.id)}
              />
            </li>
          ))}
        </ul>
      </section>

      <NewDispute fees={feesLeft} isPending={account.isPending} />
    </article>
  )
}

type ItemProps = {
  conversation: MemberConversationSummary
  fee: AccountTransaction | undefined
  isOpen: boolean
  onSelect: () => void
}

function RequestItem({ conversation, fee, isOpen, onSelect }: ItemProps) {
  const reached = STEPS.indexOf(conversation.step)
  const isAnswered = conversation.step === 'answered'
  const step = STEP_TEXT[conversation.step]
  const detailId = `request-${conversation.id}`
  return (
    <>
      <button
        type="button"
        onClick={onSelect}
        aria-expanded={isOpen}
        aria-controls={detailId}
        className="press flex min-h-16 w-full items-center gap-3 px-5 py-4 text-left hover:bg-clay/50 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-navy sm:px-10"
      >
        <span
          aria-hidden
          className={`grid size-9 flex-none place-items-center rounded-full ${
            fee ? 'bg-terracotta/10 text-terracotta-deep' : 'bg-clay'
          }`}
        >
          <Icon name={fee ? 'receipt' : 'message'} size={17} />
        </span>
        <span className="grid min-w-0 flex-1 gap-0.5">
          <span className={`break-words ${isOpen ? 'text-[17px] font-semibold' : 'font-medium'}`}>
            {conversation.subject}
          </span>
          <span className="text-[13px] text-steel">
            {t('member.sentOn').replace('{date}', SENT.format(new Date(conversation.created_at)))}
            {!isOpen && ` · ${step.short}`}
          </span>
        </span>
        {fee && (
          <span
            className={`font-semibold whitespace-nowrap tabular-nums ${isOpen ? 'text-xl tracking-[-0.03em]' : ''}`}
          >
            {money(String(Math.abs(Number(fee.amount))))}
          </span>
        )}
      </button>
      {isOpen && (
        <div id={detailId} className="fade-in grid gap-5 px-5 pb-7 sm:pr-10 sm:pl-[88px]">
          <ol className="grid grid-cols-3 gap-2">
            {STEPS.map((name, index) => (
              <li
                key={name}
                aria-current={index === reached ? 'step' : undefined}
                className="grid gap-1.5"
              >
                <span
                  aria-hidden
                  className={`h-1 rounded-full transition-colors duration-300 ${
                    index > reached ? 'bg-sand' : isAnswered ? 'bg-success' : 'bg-navy'
                  }`}
                />
                <span
                  className={`text-xs ${index <= reached ? 'font-semibold text-navy' : 'text-steel'}`}
                >
                  {STEP_TEXT[name].short}
                </span>
              </li>
            ))}
          </ol>
          {isAnswered ? (
            <p className="flex items-start gap-2.5 text-sm">
              <Icon name={step.icon} size={16} className="mt-0.5 flex-none" />
              {step.long}
            </p>
          ) : (
            <LiveStatus conversationId={conversation.id} variant="steps" />
          )}
          <Thread conversationId={conversation.id} />
        </div>
      )}
    </>
  )
}

function NewDispute({ fees, isPending }: { fees: AccountTransaction[]; isPending: boolean }) {
  const ask = useAsk()
  return (
    <section
      aria-labelledby="new-dispute"
      className="grid gap-4 border-t border-sand px-5 pt-7 pb-8 sm:px-10"
    >
      <div className="grid gap-1">
        <h2 id="new-dispute" className="text-[17px] font-semibold tracking-[-0.01em]">
          {t('member.newDispute')}
        </h2>
        <p className="text-sm text-steel">{t('member.newDisputeLead')}</p>
      </div>
      {isPending && <div aria-hidden className="h-24 animate-pulse rounded-2xl bg-clay" />}
      {!isPending && fees.length === 0 && (
        <div className="flex items-center gap-3">
          <Illustration name="refund-sent" size="xs" />
          <p className="text-sm text-steel">{t('member.noFeesLeft')}</p>
        </div>
      )}
      {fees.length > 0 && (
        <ul className="divide-y divide-sand border-y border-sand">
          {fees.map((fee) => (
            <li key={fee.id} className="flex items-center gap-3 py-3">
              <span className="grid min-w-0 flex-1">
                <span className="truncate font-medium">{fee.description}</span>
                <span className="text-[13px] text-steel tabular-nums">
                  {shortDay(fee.date)} · {money(fee.amount)}
                </span>
              </span>
              <Button size="sm" onClick={() => ask(fee)}>
                <Icon name="undo" size={15} />
                {t('member.dispute')}
              </Button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
