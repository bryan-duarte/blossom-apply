import type { CaseStatus, RefundRequestView, TransactionView } from '../shared/api/types'
import { t } from '../shared/i18n/t'

export type QueueGroup = 'decide' | 'supervisor' | 'person' | 'working' | 'done'

export const GROUP_OF_STATUS: Record<CaseStatus, QueueGroup | null> = {
  awaiting_decision: 'decide',
  awaiting_supervisor: 'supervisor',
  manual_review: 'person',
  blocked: 'person',
  needs_triage: 'person',
  investigating: 'working',
  ready: 'working',
  screening: 'working',
  refund_pending: 'done',
  resolved: 'done',
  out_of_scope: null,
}

export const GROUP_LABELS: Record<QueueGroup, string> = {
  decide: t('queue.group.decide'),
  supervisor: t('queue.group.supervisor'),
  person: t('queue.group.person'),
  working: t('queue.group.working'),
  done: t('queue.group.done'),
}

export const STATUS_LABELS: Record<CaseStatus, string> = {
  awaiting_decision: t('status.awaitingDecision'),
  awaiting_supervisor: t('status.awaitingSupervisor'),
  manual_review: t('status.manualReview'),
  blocked: t('status.blocked'),
  needs_triage: t('status.needsTriage'),
  investigating: t('status.investigating'),
  ready: t('status.ready'),
  screening: t('status.screening'),
  refund_pending: t('status.refundPending'),
  resolved: t('status.resolved'),
  out_of_scope: t('status.outOfScope'),
}

const MINUTE_MS = 60_000
const HOUR_MINUTES = 60
const DAY_HOURS = 24

export function waitingFor(since: string, now: number = Date.now()): string {
  const minutes = Math.max(0, Math.round((now - new Date(since).getTime()) / MINUTE_MS))
  if (minutes < HOUR_MINUTES) return `${minutes} min`
  const hours = Math.round(minutes / HOUR_MINUTES)
  if (hours < DAY_HOURS) return `${hours} h`
  return `${Math.round(hours / DAY_HOURS)} d`
}

const DOLLARS = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' })

export function money(amount: string): string {
  return DOLLARS.format(Number(amount))
}

export function postedBeforeDeposit(timeline: TransactionView[]): boolean {
  const lastFee = timeline.findLastIndex((entry) => entry.kind === 'fee')
  const firstDeposit = timeline.findIndex((entry) => entry.kind === 'deposit')
  return lastFee >= 0 && firstDeposit > lastFee
}

export function canDecide(role: string, request: RefundRequestView): boolean {
  if (request.status === 'pending_review') return role === 'luis' || role === 'supervisor'
  return request.status === 'awaiting_supervisor' && role === 'supervisor'
}

const FOLLOW_UP_STATUSES: CaseStatus[] = [
  'awaiting_decision',
  'manual_review',
  'needs_triage',
  'blocked',
]

export function canAskAgent(status: CaseStatus, runIsActive: boolean): boolean {
  return !runIsActive && FOLLOW_UP_STATUSES.includes(status)
}
