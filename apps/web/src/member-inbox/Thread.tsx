import { useQuery } from '@tanstack/react-query'
import { t } from '../shared/i18n/t'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon } from '../shared/ui/Icon'
import { threadQuery } from './api'

const WHEN = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
})

export function Thread({ conversationId }: { conversationId: number }) {
  const thread = useQuery(threadQuery(conversationId))

  if (thread.isPending) {
    return <div aria-hidden className="h-16 animate-pulse rounded-2xl bg-clay" />
  }
  if (thread.isError) return <ErrorNotice error={thread.error} />

  return (
    <ul className="fade-in grid gap-3 border-t border-sand pt-4" aria-live="polite">
      {thread.data.messages.map((message) => {
        const isMine = message.author === 'member'
        return (
          <li
            key={`${message.created_at}-${message.author}`}
            className={`slide-up grid max-w-[92%] gap-1 ${isMine ? 'justify-self-end' : ''}`}
          >
            <p
              className={`flex items-center gap-1.5 text-xs text-steel ${isMine ? 'justify-end' : ''}`}
            >
              {!isMine && <Icon name="bank" size={13} />}
              {isMine ? t('member.you') : t('member.creditUnion')}
              <span aria-hidden>·</span>
              {WHEN.format(new Date(message.created_at))}
            </p>
            <p
              className={`rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed break-words whitespace-pre-line ${
                isMine ? 'rounded-tr-md bg-navy text-white' : 'rounded-tl-md bg-clay'
              }`}
            >
              {message.body}
            </p>
          </li>
        )
      })}
    </ul>
  )
}
