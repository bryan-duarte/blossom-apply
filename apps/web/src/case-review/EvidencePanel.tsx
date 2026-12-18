import type { TransactionKind, TransactionView } from '../shared/api/types'
import { shortDay } from '../shared/format'
import { t } from '../shared/i18n/t'
import { Badge } from '../shared/ui/Badge'
import { Icon, type IconName } from '../shared/ui/Icon'
import { money } from './labels'

const KIND_ICONS: Record<TransactionKind, IconName> = {
  fee: 'receipt',
  payment: 'arrowOut',
  deposit: 'arrowIn',
  refund: 'undo',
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
          {entries.map((entry, index) => {
            const isFee = entry.kind === 'fee'
            return (
              <tr
                key={entry.id}
                className={`border-b border-sand last:border-b-0 ${isFee ? 'bg-terracotta/[0.06]' : ''}`}
              >
                <td className="py-3 pr-3 pl-2 whitespace-nowrap text-steel tabular-nums">
                  <span className="inline-flex items-center gap-2">
                    <span className="grid size-5 place-items-center rounded-full bg-clay text-[11px] font-semibold text-navy">
                      {index + 1}
                    </span>
                    {shortDay(entry.date)}
                  </span>
                </td>
                <td className="py-3 pr-3">
                  <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
                    <Icon name={KIND_ICONS[entry.kind]} size={15} className="text-steel" />
                    <span>{entry.description}</span>
                    {isFee && <Badge tone="accent">{t('evidence.feeMark')}</Badge>}
                  </span>
                </td>
                <td
                  className={`py-3 pr-3 text-right font-medium whitespace-nowrap tabular-nums ${
                    Number(entry.amount) > 0 ? 'text-success' : ''
                  }`}
                >
                  {money(entry.amount)}
                </td>
                <td
                  className={`py-3 pr-2 text-right whitespace-nowrap tabular-nums ${
                    Number(entry.balance_after) < 0 ? 'font-medium text-error' : 'text-steel'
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
