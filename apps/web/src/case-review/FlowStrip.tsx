import type { CaseDetail, CaseStatus } from '../shared/api/types'
import { t } from '../shared/i18n/t'

type StageId = 'sent' | 'checks' | 'assistant' | 'decide' | 'admin' | 'end'
type StageState = 'done' | 'now' | 'you' | 'next'
type Stage = { id: StageId; label: string; state: StageState }

// The stage each status waits on. Done cases have passed every stage.
const CURRENT: Record<CaseStatus, StageId | null> = {
  screening: 'checks',
  blocked: 'decide',
  needs_triage: 'decide',
  out_of_scope: null,
  ready: 'assistant',
  investigating: 'assistant',
  awaiting_decision: 'decide',
  awaiting_supervisor: 'admin',
  refund_pending: 'end',
  manual_review: 'decide',
  resolved: null,
}

const PERSON_STATUSES: CaseStatus[] = ['blocked', 'needs_triage', 'manual_review']

function endLabel(detail: CaseDetail): string {
  const request = detail.refund_request
  const lastAction = detail.decisions.at(-1)?.action
  if (detail.status === 'refund_pending') return t('flow.sending')
  if (lastAction === 'reject' || request?.recommendation === 'decline') return t('flow.reply')
  if (request?.recommendation === 'refund') return t('flow.refund')
  return t('flow.done')
}

function flowStages(detail: CaseDetail, viewerRole: string | undefined): Stage[] {
  const request = detail.refund_request
  const needsAdmin = request?.requires_supervisor === true && request.status !== 'rejected'
  const ids: StageId[] = ['sent', 'checks', 'assistant', 'decide']
  if (needsAdmin) ids.push('admin')
  ids.push('end')

  const labels: Record<StageId, string> = {
    sent: t('flow.sent'),
    checks: t('flow.checks'),
    assistant: t('flow.assistant'),
    decide: PERSON_STATUSES.includes(detail.status) ? t('flow.person') : t('flow.reviewer'),
    admin: t('flow.admin'),
    end: endLabel(detail),
  }
  const current = CURRENT[detail.status]
  const currentIndex = current === null ? ids.length : ids.indexOf(current)
  const yours = (id: StageId) =>
    (id === 'decide' && viewerRole === 'luis') || (id === 'admin' && viewerRole === 'supervisor')

  return ids.map((id, index) => {
    let state: StageState = 'next'
    if (index < currentIndex) state = 'done'
    else if (index === currentIndex) state = yours(id) ? 'you' : 'now'
    return { id, label: labels[id], state }
  })
}

const STATE_LABELS: Record<StageState, string> = {
  done: t('flow.done'),
  now: t('flow.now'),
  you: t('flow.you'),
  next: t('flow.next'),
}

const BAR: Record<StageState, string> = {
  done: 'bg-navy',
  now: 'bg-navy/60 animate-pulse',
  you: 'bg-terracotta',
  next: 'bg-sand',
}

const STATE_TEXT: Record<StageState, string> = {
  done: 'text-steel',
  now: 'text-navy',
  you: 'text-navy',
  next: 'text-ash',
}

// Where the case is in the whole flow, the same strip for every person who opens it.
export function FlowStrip({ detail, viewerRole }: { detail: CaseDetail; viewerRole?: string }) {
  const stages = flowStages(detail, viewerRole)
  return (
    <nav aria-label={t('flow.label')} className="-mx-1 overflow-x-auto px-1">
      <ol className="grid min-w-[520px] auto-cols-fr grid-flow-col gap-1.5">
        {stages.map((stage) => {
          const active = stage.state === 'now' || stage.state === 'you'
          return (
            <li
              key={stage.id}
              aria-current={active ? 'step' : undefined}
              className="grid content-start gap-1.5"
            >
              <span aria-hidden className={`h-1.5 rounded-full ${BAR[stage.state]}`} />
              <span className={`text-xs font-semibold ${STATE_TEXT[stage.state]}`}>
                {STATE_LABELS[stage.state]}
              </span>
              <span
                className={`text-[13px] leading-snug ${
                  active
                    ? 'font-semibold text-navy'
                    : stage.state === 'next'
                      ? 'text-ash'
                      : 'text-graphite'
                }`}
              >
                {stage.label}
              </span>
            </li>
          )
        })}
      </ol>
    </nav>
  )
}
