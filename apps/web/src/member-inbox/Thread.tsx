import { useQuery } from '@tanstack/react-query'
import { t } from '../shared/i18n/t'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { StatusSteps } from '../shared/ui/StatusSteps'
import { threadQuery } from './api'

const STEPS = [
  { key: 'received', label: t('member.step.received') },
  { key: 'in_review', label: t('member.step.inReview') },
  { key: 'answered', label: t('member.step.answered') },
]

export function Thread({ conversationId }: { conversationId: number }) {
  const thread = useQuery(threadQuery(conversationId))

  if (thread.isPending) {
    return (
      <div aria-hidden className="space-y-3">
        <div className="h-6 w-1/3 animate-pulse rounded bg-navy/10" />
        <div className="h-16 animate-pulse rounded bg-navy/5" />
      </div>
    )
  }
  if (thread.isError) return <ErrorNotice error={thread.error} />

  const conversation = thread.data
  return (
    <article className="fade-in space-y-6">
      <h2 className="text-lg font-semibold">{conversation.subject}</h2>
      <ul className="space-y-3" aria-live="polite">
        {conversation.messages.map((message) => (
          <li
            key={`${message.created_at}-${message.author}`}
            className={`slide-up rounded-lg px-4 py-3 text-sm ${
              message.author === 'member' ? 'border border-navy/10 bg-white' : 'bg-navy text-white'
            }`}
          >
            <p className="mb-1 text-xs opacity-70">
              {message.author === 'member' ? t('member.you') : t('member.creditUnion')}
            </p>
            <p className="leading-relaxed whitespace-pre-line">{message.body}</p>
          </li>
        ))}
      </ul>
      <StatusSteps steps={STEPS} current={conversation.step} />
    </article>
  )
}
