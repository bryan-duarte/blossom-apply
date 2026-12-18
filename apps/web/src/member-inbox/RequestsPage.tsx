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
import { Card } from '../shared/ui/Card'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { Illustration } from '../shared/ui/Illustration'
import { PageHeader } from '../shared/ui/PageHeader'
import { accountQuery, conversationsQuery } from './api'
import { useAsk } from './ask'
import { Thread } from './Thread'

const STEPS: MemberStatusStep[] = ['received', 'in_review', 'answered']

const STEP_TEXT: Record<MemberStatusStep, { short: string; long: string; icon: IconName }> = {
  received: { short: t('member.short.received'), long: t('member.step.received'), icon: 'inbox' },
  in_review: { short: t('member.short.inReview'), long: t('member.step.inReview'), icon: 'clock' },
  answered: { short: t('member.short.answered'), long: t('member.step.answered'), icon: 'check' },
}

const SENT = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' })

type Tab = 'open' | 'answered'

export function RequestsPage() {
  const conversations = useQuery(conversationsQuery)
  const account = useQuery(accountQuery)
  const [tab, setTab] = useState<Tab>('open')

  const all = conversations.data ?? []
  const open = all.filter((item) => item.step !== 'answered')
  const answered = all.filter((item) => item.step === 'answered')
  const shown = tab === 'open' ? open : answered
  const transactions = account.data?.transactions ?? []
  const asked = new Set(all.map((item) => item.transaction_id))
  const feesLeft = transactions.filter((entry) => entry.refundable_fee && !asked.has(entry.id))

  const tabs: { id: Tab; label: string; count: number }[] = [
    { id: 'open', label: t('member.tab.open'), count: open.length },
    { id: 'answered', label: t('member.tab.answered'), count: answered.length },
  ]

  return (
    <>
      <PageHeader
        icon="message"
        title={t('member.requests')}
        lead={
          conversations.data &&
          t('member.requestsLead')
            .replace('{open}', String(open.length))
            .replace('{answered}', String(answered.length))
        }
      />
      <div className="grid items-start gap-6 *:min-w-0 lg:grid-cols-[minmax(0,1fr)_360px]">
        <div className="grid gap-4">
          <div
            role="tablist"
            aria-label={t('member.requests')}
            className="flex gap-1 justify-self-start rounded-full border border-sand bg-white p-1"
          >
            {tabs.map((item) => (
              <button
                key={item.id}
                type="button"
                role="tab"
                aria-selected={tab === item.id}
                onClick={() => setTab(item.id)}
                className={`press flex min-h-9 items-center gap-2 rounded-full px-4 text-sm font-medium focus-visible:outline-2 focus-visible:outline-navy ${
                  tab === item.id ? 'bg-navy text-white' : 'text-steel hover:text-navy'
                }`}
              >
                {item.label}
                <span className="tabular-nums">{item.count}</span>
              </button>
            ))}
          </div>
          {conversations.isPending && (
            <div aria-hidden className="h-48 animate-pulse rounded-3xl bg-white/70" />
          )}
          {conversations.isError && <ErrorNotice error={conversations.error} />}
          {conversations.data && shown.length === 0 && (
            <div className="grid justify-items-center gap-3 rounded-3xl border border-dashed border-fog p-8 text-center">
              <Illustration name="empty-tray" size="md" />
              <p className="max-w-sm text-sm text-steel">
                {tab === 'open' ? t('member.noOpen') : t('member.noAnswered')}
              </p>
            </div>
          )}
          {shown.map((conversation) => (
            <RequestCard
              key={conversation.id}
              conversation={conversation}
              fee={transactions.find((entry) => entry.id === conversation.transaction_id)}
            />
          ))}
        </div>
        <NewDispute fees={feesLeft} isPending={account.isPending} />
      </div>
    </>
  )
}

function RequestCard({
  conversation,
  fee,
}: {
  conversation: MemberConversationSummary
  fee: AccountTransaction | undefined
}) {
  const [showThread, setShowThread] = useState(false)
  const reached = STEPS.indexOf(conversation.step)
  const isAnswered = conversation.step === 'answered'
  const step = STEP_TEXT[conversation.step]
  const threadId = `thread-${conversation.id}`
  return (
    <section className="grid gap-5 rounded-3xl border border-sand bg-white p-5 sm:p-6">
      <div className="flex items-start justify-between gap-4">
        <div className="flex min-w-0 items-start gap-3">
          <span
            aria-hidden
            className={`grid size-9 flex-none place-items-center rounded-full ${
              fee ? 'bg-terracotta/10 text-terracotta-deep' : 'bg-clay'
            }`}
          >
            <Icon name={fee ? 'receipt' : 'message'} size={17} />
          </span>
          <div className="grid min-w-0 gap-0.5">
            <h2 className="text-[17px] font-semibold break-words">{conversation.subject}</h2>
            <p className="text-[13px] text-steel">
              {t('member.sentOn').replace('{date}', SENT.format(new Date(conversation.created_at)))}
            </p>
          </div>
        </div>
        {fee && (
          <span className="text-2xl font-bold tracking-[-0.03em] whitespace-nowrap tabular-nums">
            {money(String(Math.abs(Number(fee.amount))))}
          </span>
        )}
      </div>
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
      <p className="flex items-start gap-3 rounded-2xl bg-clay/70 px-4 py-3 text-sm">
        <Icon name={step.icon} size={16} className="mt-0.5 flex-none" />
        {step.long}
      </p>
      <div className="grid gap-3">
        <Button
          size="sm"
          aria-expanded={showThread}
          aria-controls={threadId}
          onClick={() => setShowThread(!showThread)}
          className="justify-self-start"
        >
          <Icon name="message" size={15} />
          {showThread ? t('member.hideMessages') : t('member.showMessages')}
          <Icon
            name="chevronDown"
            size={15}
            className={`transition-transform duration-200 ${showThread ? 'rotate-180' : ''}`}
          />
        </Button>
        {showThread && (
          <div id={threadId}>
            <Thread conversationId={conversation.id} />
          </div>
        )}
      </div>
    </section>
  )
}

function NewDispute({ fees, isPending }: { fees: AccountTransaction[]; isPending: boolean }) {
  const ask = useAsk()
  return (
    <Card title={t('member.newDispute')} icon="undo" description={t('member.newDisputeLead')}>
      {isPending && <div aria-hidden className="h-24 animate-pulse rounded-2xl bg-clay" />}
      {!isPending && fees.length === 0 && (
        <div className="grid justify-items-center gap-2 py-2 text-center">
          <Illustration name="refund-sent" size="sm" />
          <p className="text-sm text-steel">{t('member.noFeesLeft')}</p>
        </div>
      )}
      {fees.length > 0 && (
        <ul className="divide-y divide-sand">
          {fees.map((fee) => (
            <li key={fee.id} className="flex items-center gap-3 py-3 first:pt-0 last:pb-0">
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
    </Card>
  )
}
