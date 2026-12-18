import { useState } from 'react'
import type { CheckView, RefundRequestView } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { TransactionList } from './EvidencePanel'
import { money } from './labels'

const PERCENT = 100

function passedLine(check: CheckView, request: RefundRequestView): string {
  switch (check.check_id) {
    case 'R01':
      return t('rule.R01')
    case 'R02':
      return t('rule.R02')
    case 'R03':
      return t('rule.R03').replace('{count}', String(request.standing.refunds_last_12_months))
    case 'R04':
      return t('rule.R04')
    case 'R05':
      return t('rule.R05')
    case 'R06':
      return check.requires_supervisor
        ? t('rule.R06.supervisor').replace('{amount}', money(request.amount))
        : t('rule.R06').replace('{amount}', money(request.amount))
    case 'R07':
      return t('rule.R07')
    default:
      return t('rule.R08').replace(
        '{confidence}',
        String(Math.round(request.agent_confidence * PERCENT)),
      )
  }
}

function evidenceFor(checkId: string, request: RefundRequestView) {
  if (checkId === 'R01' || checkId === 'R02') return request.timeline
  if (checkId === 'R03') return request.refund_history
  return null
}

const MARKS: Record<CheckView['effect'], { symbol: string; className: string; label: string }> = {
  pass: { symbol: '✓', className: 'text-success', label: t('rule.passed') },
  review: { symbol: '!', className: 'text-terracotta', label: t('rule.review') },
  block: { symbol: '×', className: 'text-error', label: t('rule.blocked') },
  not_run: { symbol: '·', className: 'text-navy/40', label: t('rule.notRun') },
}

export function RuleChecklist({ request }: { request: RefundRequestView }) {
  const [openRule, setOpenRule] = useState<string | null>(null)
  return (
    <ul className="space-y-1">
      {request.rule_results.map((check) => {
        const evidence = evidenceFor(check.check_id, request)
        const mark = MARKS[check.effect]
        const line = check.effect === 'pass' ? passedLine(check, request) : check.message
        const isOpen = openRule === check.check_id
        return (
          <li key={check.check_id} className="rounded-md">
            <div className="flex items-start justify-between gap-4 py-1.5 text-sm">
              <span className="flex gap-2">
                <span className={`w-4 font-semibold ${mark.className}`} aria-label={mark.label}>
                  {mark.symbol}
                </span>
                <span>{line}</span>
              </span>
              {evidence && (
                <button
                  type="button"
                  aria-expanded={isOpen}
                  onClick={() => setOpenRule(isOpen ? null : check.check_id)}
                  className="shrink-0 text-navy/60 underline-offset-4 hover:text-navy hover:underline focus-visible:outline-2 focus-visible:outline-navy"
                >
                  {isOpen ? t('rule.hideEvidence') : t('rule.showEvidence')}
                </button>
              )}
            </div>
            {isOpen && evidence && (
              <div className="slide-up mb-2 ml-6 rounded-md bg-clay/60 p-3">
                <TransactionList entries={evidence} />
              </div>
            )}
          </li>
        )
      })}
    </ul>
  )
}
