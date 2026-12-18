import type { TransactionView } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { money } from './labels'

const ORDER_DIGITS = 4

function postingOrder(ref: string): string {
  return ref.slice(-ORDER_DIGITS)
}

export function TransactionList({ entries }: { entries: TransactionView[] }) {
  if (entries.length === 0) return <p className="text-sm text-steel">{t('evidence.none')}</p>
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <caption className="sr-only">{t('evidence.caption')}</caption>
        <thead className="text-left text-[13px] text-steel">
          <tr className="border-b border-sand">
            <th className="py-2 pr-3 font-medium">{t('evidence.order')}</th>
            <th className="py-2 pr-3 font-medium">{t('evidence.description')}</th>
            <th className="py-2 pr-3 text-right font-medium">{t('evidence.amount')}</th>
            <th className="py-2 text-right font-medium">{t('evidence.balance')}</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((entry) => {
            const isFee = entry.kind === 'fee'
            return (
              <tr
                key={entry.id}
                className={`border-b border-sand ${isFee ? 'bg-terracotta/7' : ''}`}
              >
                <td
                  className={`py-2.5 pr-3 whitespace-nowrap text-steel tabular-nums ${
                    isFee ? 'shadow-[inset_3px_0_0_var(--color-terracotta)] pl-3' : ''
                  }`}
                >
                  {entry.date} · {postingOrder(entry.posting_ref)}
                </td>
                <td className="py-2.5 pr-3">
                  {entry.description}
                  {isFee && (
                    <span className="ml-2 text-[13px] font-semibold text-terracotta">
                      {t('evidence.feeMark')}
                    </span>
                  )}
                </td>
                <td
                  className={`py-2.5 pr-3 text-right whitespace-nowrap tabular-nums ${
                    Number(entry.amount) > 0 ? 'text-success' : ''
                  }`}
                >
                  {money(entry.amount)}
                </td>
                <td
                  className={`py-2.5 text-right whitespace-nowrap tabular-nums ${
                    Number(entry.balance_after) < 0 ? 'text-error' : 'text-steel'
                  }`}
                >
                  {money(entry.balance_after)}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
