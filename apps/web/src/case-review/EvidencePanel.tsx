import type { TransactionView } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { money } from './labels'

const ORDER_DIGITS = 4

function postingOrder(ref: string): string {
  return ref.slice(-ORDER_DIGITS)
}

export function TransactionList({ entries }: { entries: TransactionView[] }) {
  if (entries.length === 0) return <p className="text-sm text-navy/60">{t('evidence.none')}</p>
  return (
    <table className="w-full text-sm">
      <caption className="sr-only">{t('evidence.caption')}</caption>
      <thead className="text-left text-xs text-navy/60">
        <tr>
          <th className="py-1 font-normal">{t('evidence.order')}</th>
          <th className="py-1 font-normal">{t('evidence.description')}</th>
          <th className="py-1 text-right font-normal">{t('evidence.amount')}</th>
          <th className="py-1 text-right font-normal">{t('evidence.balance')}</th>
        </tr>
      </thead>
      <tbody>
        {entries.map((entry) => (
          <tr
            key={entry.id}
            className={entry.kind === 'fee' ? 'bg-terracotta/10 font-medium' : undefined}
          >
            <td className="py-1.5 pr-2 tabular-nums text-navy/60">
              {entry.date} · {postingOrder(entry.posting_ref)}
            </td>
            <td className="py-1.5 pr-2">{entry.description}</td>
            <td className="py-1.5 text-right tabular-nums">{money(entry.amount)}</td>
            <td className="py-1.5 text-right tabular-nums text-navy/60">
              {money(entry.balance_after)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
