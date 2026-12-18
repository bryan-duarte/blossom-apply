import { useState } from 'react'
import type { CheckView, RefundRequestView } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Icon, type IconName } from '../shared/ui/Icon'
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

const MARKS: Record<CheckView['effect'], { icon: IconName; className: string; label: string }> = {
  pass: { icon: 'check', className: 'bg-success text-white', label: t('rule.passed') },
  review: { icon: 'bang', className: 'bg-navy text-white', label: t('rule.review') },
  block: { icon: 'x', className: 'bg-error text-white', label: t('rule.blocked') },
  not_run: { icon: 'dash', className: 'bg-sand text-steel', label: t('rule.notRun') },
}

export function RuleChecklist({ request }: { request: RefundRequestView }) {
  const [openRule, setOpenRule] = useState<string | null>(null)
  return (
    <ul className="divide-y divide-sand">
      {request.rule_results.map((check) => {
        const evidence = evidenceFor(check.check_id, request)
        const mark = MARKS[check.effect]
        const line = check.effect === 'pass' ? passedLine(check, request) : check.message
        const isOpen = openRule === check.check_id
        return (
          <li key={check.check_id} className="py-3 first:pt-0 last:pb-0">
            <div className="grid grid-cols-[22px_minmax(0,1fr)_auto] items-start gap-3">
              <span
                className={`mt-0.5 grid size-[22px] place-items-center rounded-full ${mark.className}`}
              >
                <Icon name={mark.icon} size={13} strokeWidth={2.8} />
              </span>
              <span>
                {line}
                <span className="block text-[13px] text-steel">{mark.label}</span>
              </span>
              {evidence && (
                <button
                  type="button"
                  aria-expanded={isOpen}
                  onClick={() => setOpenRule(isOpen ? null : check.check_id)}
                  className="min-h-8 text-sm text-navy underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-navy"
                >
                  {isOpen ? t('rule.hideEvidence') : t('rule.showEvidence')}
                </button>
              )}
            </div>
            {isOpen && evidence && (
              <div className="slide-up mt-3 ml-[34px] rounded-2xl bg-clay p-3">
                <TransactionList entries={evidence} />
              </div>
            )}
          </li>
        )
      })}
    </ul>
  )
}
