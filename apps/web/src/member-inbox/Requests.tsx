import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import type { MemberConversationSummary, MemberStatusStep } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { conversationsQuery } from './api'
import { Thread } from './Thread'

const STEPS: MemberStatusStep[] = ['received', 'in_review', 'answered']

const STEP_TEXT: Record<MemberStatusStep, { short: string; long: string }> = {
  received: { short: t('member.short.received'), long: t('member.step.received') },
  in_review: { short: t('member.short.inReview'), long: t('member.step.inReview') },
  answered: { short: t('member.short.answered'), long: t('member.step.answered') },
}

export function Requests() {
  const conversations = useQuery(conversationsQuery)
  return (
    <aside aria-labelledby="requests-title" className="grid gap-3">
      <h2 id="requests-title" className="text-xl font-semibold tracking-[-0.02em]">
        {t('member.requests')}
      </h2>
      {conversations.isPending && (
        <div aria-hidden className="h-28 animate-pulse rounded-[20px] bg-white/70" />
      )}
      {conversations.isError && <ErrorNotice error={conversations.error} />}
      {conversations.data?.length === 0 && (
        <p className="rounded-[20px] border border-dashed border-fog p-5 text-sm text-steel">
          {t('member.empty')}
        </p>
      )}
      {conversations.data?.map((conversation) => (
        <RequestCard key={conversation.id} conversation={conversation} />
      ))}
    </aside>
  )
}

function RequestCard({ conversation }: { conversation: MemberConversationSummary }) {
  const [open, setOpen] = useState(false)
  const reached = STEPS.indexOf(conversation.step)
  const isAnswered = conversation.step === 'answered'
  return (
    <section className="grid gap-3 rounded-[20px] border border-sand bg-white p-5">
      <h3 className="font-semibold">{conversation.subject}</h3>
      <ol className="grid grid-cols-3 gap-1.5" aria-label={STEP_TEXT[conversation.step].short}>
        {STEPS.map((step, index) => (
          <li
            key={step}
            aria-current={index === reached ? 'step' : undefined}
            className={`h-1 rounded-full transition-colors duration-300 ${
              index > reached ? 'bg-sand' : isAnswered ? 'bg-success' : 'bg-navy'
            }`}
          >
            <span className="sr-only">{STEP_TEXT[step].short}</span>
          </li>
        ))}
      </ol>
      <p className="text-sm">
        <span className="font-semibold">{STEP_TEXT[conversation.step].short}.</span>{' '}
        {STEP_TEXT[conversation.step].long}
      </p>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="min-h-8 justify-self-start text-sm underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-navy"
      >
        {open ? t('member.hideMessages') : t('member.showMessages')}
      </button>
      {open && <Thread conversationId={conversation.id} />}
    </section>
  )
}
