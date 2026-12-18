import { useQuery } from '@tanstack/react-query'
import type {
  AccountTransaction,
  MemberConversationSummary,
  MemberStatusStep,
} from '../shared/api/types'
import { money, shortDay } from '../shared/format'
import { t } from '../shared/i18n/t'
import { Badge } from '../shared/ui/Badge'
import { Button } from '../shared/ui/Button'
import { conversationsQuery } from './api'

const STEP_LABELS: Record<MemberStatusStep, string> = {
  received: t('member.short.received'),
  in_review: t('member.short.inReview'),
  answered: t('member.short.answered'),
}

type Props = {
  transactions: AccountTransaction[]
  onAskRefund: (transaction: AccountTransaction) => void
}

function byDay(transactions: AccountTransaction[]): [string, AccountTransaction[]][] {
  const days = new Map<string, AccountTransaction[]>()
  for (const transaction of transactions) {
    days.set(transaction.date, [...(days.get(transaction.date) ?? []), transaction])
  }
  return [...days.entries()]
}

export function Activity({ transactions, onAskRefund }: Props) {
  const conversations = useQuery(conversationsQuery)
  const requestFor = new Map<number, MemberConversationSummary>()
  for (const conversation of conversations.data ?? []) {
    if (conversation.transaction_id) requestFor.set(conversation.transaction_id, conversation)
  }

  return (
    <div>
      {byDay(transactions).map(([day, entries]) => (
        <div key={day}>
          <h3 className="pt-5 pb-1 text-sm font-medium text-steel">{shortDay(day)}</h3>
          <ul>
            {entries.map((entry) => {
              const request = requestFor.get(entry.id)
              const isCredit = Number(entry.amount) > 0
              return (
                <li
                  key={entry.id}
                  className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-2 border-t border-sand py-3.5"
                >
                  <span className="min-w-0">
                    <span className="block font-medium break-words">{entry.description}</span>
                    {entry.refundable_fee && (
                      <span className="text-sm text-steel">{t('member.fee')}</span>
                    )}
                  </span>
                  <span className="text-right">
                    <span
                      className={`block font-semibold tabular-nums ${isCredit ? 'text-success' : ''}`}
                    >
                      {isCredit ? '+' : ''}
                      {money(entry.amount)}
                    </span>
                    <span className="block text-[13px] text-steel tabular-nums">
                      {money(entry.balance_after)}
                    </span>
                  </span>
                  {entry.refundable_fee && (
                    <span className="col-span-2">
                      {request ? (
                        <Badge tone={request.step === 'answered' ? 'success' : 'neutral'}>
                          {STEP_LABELS[request.step]}
                        </Badge>
                      ) : (
                        <Button size="sm" onClick={() => onAskRefund(entry)}>
                          {t('member.askRefund')}
                        </Button>
                      )}
                    </span>
                  )}
                </li>
              )
            })}
          </ul>
        </div>
      ))}
    </div>
  )
}
