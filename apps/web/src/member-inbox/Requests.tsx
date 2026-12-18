import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import type { MemberConversationSummary, MemberStatusStep } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Badge } from '../shared/ui/Badge'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { conversationsQuery } from './api'
import { Thread } from './Thread'

const STEPS: MemberStatusStep[] = ['received', 'in_review', 'answered']

const STEP_TEXT: Record<MemberStatusStep, { short: string; long: string; icon: IconName }> = {
  received: { short: t('member.short.received'), long: t('member.step.received'), icon: 'inbox' },
  in_review: { short: t('member.short.inReview'), long: t('member.step.inReview'), icon: 'clock' },
  answered: { short: t('member.short.answered'), long: t('member.step.answered'), icon: 'check' },
}

const FIRST_SHOWN = 4

const SENT = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' })

export function Requests() {
  const conversations = useQuery(conversationsQuery)
  const [showAll, setShowAll] = useState(false)
  const all = conversations.data ?? []
  const shown = showAll ? all : all.slice(0, FIRST_SHOWN)
  return (
    <aside aria-labelledby="requests-title" className="grid gap-3">
      <div className="flex items-center justify-between gap-3 px-1">
        <h2 id="requests-title" className="text-lg font-semibold tracking-[-0.02em]">
          {t('member.requests')}
        </h2>
        {conversations.data && conversations.data.length > 0 && (
          <span className="min-w-7 rounded-full bg-white px-2 text-center text-[13px] leading-6 font-semibold tabular-nums">
            {conversations.data.length}
          </span>
        )}
      </div>
      {conversations.isPending && (
        <div aria-hidden className="h-36 animate-pulse rounded-3xl bg-white/70" />
      )}
      {conversations.isError && <ErrorNotice error={conversations.error} />}
      {conversations.data?.length === 0 && (
        <div className="grid justify-items-start gap-2 rounded-3xl border border-dashed border-fog p-5">
          <Icon name="message" size={20} className="text-steel" />
          <p className="text-sm text-steel">{t('member.empty')}</p>
        </div>
      )}
      {shown.map((conversation) => (
        <RequestCard key={conversation.id} conversation={conversation} />
      ))}
      {all.length > FIRST_SHOWN && (
        <button
          type="button"
          aria-expanded={showAll}
          onClick={() => setShowAll(!showAll)}
          className="press flex min-h-11 items-center justify-center gap-2 rounded-full border border-sand bg-white text-sm font-medium hover:border-fog focus-visible:outline-2 focus-visible:outline-navy"
        >
          {showAll
            ? t('member.showFewer')
            : t('member.showAll').replace('{count}', String(all.length))}
          <Icon
            name="chevronDown"
            size={15}
            className={`transition-transform duration-200 ${showAll ? 'rotate-180' : ''}`}
          />
        </button>
      )}
    </aside>
  )
}

function RequestCard({ conversation }: { conversation: MemberConversationSummary }) {
  const [open, setOpen] = useState(false)
  const reached = STEPS.indexOf(conversation.step)
  const isAnswered = conversation.step === 'answered'
  const step = STEP_TEXT[conversation.step]
  const threadId = `thread-${conversation.id}`
  return (
    <section className="grid gap-4 rounded-3xl border border-sand bg-white p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="grid min-w-0 gap-0.5">
          <h3 className="font-semibold break-words">{conversation.subject}</h3>
          <p className="text-[13px] text-steel">
            {t('member.sentOn').replace('{date}', SENT.format(new Date(conversation.created_at)))}
          </p>
        </div>
        <Badge tone={isAnswered ? 'success' : 'neutral'} icon={step.icon}>
          {step.short}
        </Badge>
      </div>
      <ol className="grid grid-cols-3 gap-1.5">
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
              className={`text-xs ${index <= reached ? 'font-medium text-navy' : 'text-steel'}`}
            >
              {STEP_TEXT[name].short}
            </span>
          </li>
        ))}
      </ol>
      <p className="text-sm text-steel">{step.long}</p>
      <button
        type="button"
        aria-expanded={open}
        aria-controls={threadId}
        onClick={() => setOpen(!open)}
        className="press -mx-2 flex min-h-9 items-center gap-2 justify-self-start rounded-full px-3 text-sm font-medium hover:bg-clay focus-visible:outline-2 focus-visible:outline-navy"
      >
        <Icon name="message" size={16} />
        {open ? t('member.hideMessages') : t('member.showMessages')}
        <Icon
          name="chevronDown"
          size={15}
          className={`transition-transform duration-200 ${open ? 'rotate-180' : ''}`}
        />
      </button>
      {open && (
        <div id={threadId}>
          <Thread conversationId={conversation.id} />
        </div>
      )}
    </section>
  )
}
