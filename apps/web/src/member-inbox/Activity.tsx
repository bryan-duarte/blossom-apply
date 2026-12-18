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
import { Icon, type IconName } from '../shared/ui/Icon'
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

function iconFor(entry: AccountTransaction): IconName {
  if (Number(entry.amount) > 0) return 'arrowIn'
  return entry.refundable_fee ? 'receipt' : 'arrowOut'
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
          <h3 className="pt-5 pb-1.5 text-[13px] font-semibold text-steel">{shortDay(day)}</h3>
          <ul>
            {entries.map((entry) => {
              const request = requestFor.get(entry.id)
              const isCredit = Number(entry.amount) > 0
              return (
                <li
                  key={entry.id}
                  className="grid grid-cols-[36px_minmax(0,1fr)_auto] items-start gap-x-3.5 border-t border-sand py-3.5"
                >
                  <span
                    aria-hidden
                    className={`grid size-9 place-items-center rounded-full ${
                      entry.refundable_fee ? 'bg-terracotta/10 text-terracotta-deep' : 'bg-clay'
                    }`}
                  >
                    <Icon name={iconFor(entry)} size={17} />
                  </span>
                  <span className="grid min-w-0 gap-1.5 pt-0.5">
                    <span className="font-medium break-words">{entry.description}</span>
                    {entry.refundable_fee && (
                      <span className="flex flex-wrap items-center gap-2">
                        <Badge tone="accent">{t('member.fee')}</Badge>
                        {request ? (
                          <Badge
                            tone={request.step === 'answered' ? 'success' : 'neutral'}
                            icon={request.step === 'answered' ? 'check' : 'clock'}
                          >
                            {STEP_LABELS[request.step]}
                          </Badge>
                        ) : (
                          <Button size="sm" onClick={() => onAskRefund(entry)}>
                            <Icon name="undo" size={15} />
                            {t('member.askRefund')}
                          </Button>
                        )}
                      </span>
                    )}
                  </span>
                  <span className="pt-0.5 text-right">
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
                </li>
              )
            })}
          </ul>
        </div>
      ))}
    </div>
  )
}
