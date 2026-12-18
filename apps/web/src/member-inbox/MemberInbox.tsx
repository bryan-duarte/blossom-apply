import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import type { MemberStatusStep } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { conversationsQuery } from './api'
import { NewMessageForm } from './NewMessageForm'
import { Thread } from './Thread'

const STEP_LABELS: Record<MemberStatusStep, string> = {
  received: t('member.short.received'),
  in_review: t('member.short.inReview'),
  answered: t('member.short.answered'),
}

type Selection = { kind: 'new' } | { kind: 'thread'; id: number } | { kind: 'none' }

export function MemberInbox() {
  const conversations = useQuery(conversationsQuery)
  const [selection, setSelection] = useState<Selection>({ kind: 'none' })

  return (
    <section className="grid gap-6 md:grid-cols-[16rem_1fr]">
      <aside className="space-y-3">
        <h1 className="text-2xl font-semibold">{t('member.title')}</h1>
        <Button variant="primary" className="w-full" onClick={() => setSelection({ kind: 'new' })}>
          {t('member.newMessage')}
        </Button>
        {conversations.isPending && (
          <div aria-hidden className="space-y-2">
            <div className="h-12 animate-pulse rounded-md bg-navy/5" />
            <div className="h-12 animate-pulse rounded-md bg-navy/5" />
          </div>
        )}
        {conversations.isError && <ErrorNotice error={conversations.error} />}
        {conversations.data?.length === 0 && (
          <p className="text-sm text-navy/60">{t('member.empty')}</p>
        )}
        <ul className="space-y-1">
          {conversations.data?.map((conversation) => {
            const isSelected = selection.kind === 'thread' && selection.id === conversation.id
            return (
              <li key={conversation.id}>
                <button
                  type="button"
                  onClick={() => setSelection({ kind: 'thread', id: conversation.id })}
                  aria-current={isSelected || undefined}
                  className={`press w-full rounded-md px-3 py-2 text-left focus-visible:outline-2 focus-visible:outline-navy ${
                    isSelected ? 'bg-white shadow-sm' : 'hover:bg-white/60'
                  }`}
                >
                  <span className="block text-sm font-medium">{conversation.subject}</span>
                  <span className="block text-xs text-navy/60">
                    {STEP_LABELS[conversation.step]}
                  </span>
                </button>
              </li>
            )
          })}
        </ul>
      </aside>
      <div className="rounded-lg border border-navy/10 bg-white/60 p-6">
        {selection.kind === 'new' && (
          <NewMessageForm
            onSent={(id) => setSelection({ kind: 'thread', id })}
            onCancel={() => setSelection({ kind: 'none' })}
          />
        )}
        {selection.kind === 'thread' && <Thread conversationId={selection.id} />}
        {selection.kind === 'none' && <p className="text-sm text-navy/60">{t('member.pick')}</p>}
      </div>
    </section>
  )
}
