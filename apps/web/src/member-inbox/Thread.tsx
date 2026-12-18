import { useQuery } from '@tanstack/react-query'
import { t } from '../shared/i18n/t'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { threadQuery } from './api'

export function Thread({ conversationId }: { conversationId: number }) {
  const thread = useQuery(threadQuery(conversationId))

  if (thread.isPending) {
    return <div aria-hidden className="h-16 animate-pulse rounded-2xl bg-clay" />
  }
  if (thread.isError) return <ErrorNotice error={thread.error} />

  return (
    <ul className="fade-in grid gap-2" aria-live="polite">
      {thread.data.messages.map((message) => (
        <li
          key={`${message.created_at}-${message.author}`}
          className={`slide-up rounded-2xl px-4 py-3 text-sm ${
            message.author === 'member' ? 'bg-clay' : 'bg-navy text-white'
          }`}
        >
          <p className="mb-1 text-[13px] opacity-75">
            {message.author === 'member' ? t('member.you') : t('member.creditUnion')}
          </p>
          <p className="leading-relaxed break-words whitespace-pre-line">{message.body}</p>
        </li>
      ))}
    </ul>
  )
}
