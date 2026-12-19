import type { CaseStatus, RefundRequestView, TransactionView } from '../shared/api/types'
import type { BadgeTone } from '../shared/ui/Badge'

export { money } from '../shared/format'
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

export const STATUS_TONES: Record<CaseStatus, BadgeTone> = {
  awaiting_decision: 'neutral',
  awaiting_supervisor: 'neutral',
  manual_review: 'error',
  blocked: 'error',
  needs_triage: 'neutral',
  investigating: 'working',
  ready: 'working',
  screening: 'working',
  refund_pending: 'success',
  resolved: 'success',
  out_of_scope: 'outline',
}

// Whose turn a case is, for the person who looks at it. Every screen shows the same answer.
export type Turn = 'you' | 'working' | 'waiting' | 'person' | 'done'

export function turnOf(status: CaseStatus, viewerRole: string | undefined): Turn {
  const group = GROUP_OF_STATUS[status]
  if (group === 'decide') return viewerRole === 'supervisor' ? 'waiting' : 'you'
  if (group === 'supervisor') return viewerRole === 'supervisor' ? 'you' : 'waiting'
  if (group === 'working') return 'working'
  if (group === 'person') return 'person'
  return 'done'
}

export const TURN_TONES: Record<Turn, BadgeTone> = {
  you: 'outline',
  working: 'working',
  waiting: 'neutral',
  person: 'neutral',
  done: 'success',
}

export function statusLabel(status: CaseStatus, viewerRole: string | undefined): string {
  if (status === 'awaiting_supervisor' && viewerRole === 'supervisor') {
    return t('status.yourApproval')
  }
  if (status === 'awaiting_decision' && viewerRole === 'supervisor') return t('group.decide')
  return STATUS_LABELS[status]
}

// The groups of the case list, the ones that need this person first.
export function groupOrder(viewerRole: string | undefined): QueueGroup[] {
  return viewerRole === 'supervisor'
    ? ['supervisor', 'decide', 'working', 'person', 'done']
    : ['decide', 'working', 'supervisor', 'person', 'done']
}

const GROUP_TITLES: Record<Exclude<QueueGroup, 'supervisor'>, string> = {
  decide: t('group.decide'),
  working: t('group.working'),
  person: t('group.person'),
  done: t('group.done'),
}

export function groupTitle(group: QueueGroup, viewerRole: string | undefined): string {
  if (group === 'supervisor') {
    return viewerRole === 'supervisor' ? t('group.supervisorMine') : t('group.supervisorOther')
  }
  return GROUP_TITLES[group]
}

const SECOND_MS = 1000
const MINUTE_SECONDS = 60

// Time since a moment, for things that change by the second, such as a run.
export function elapsed(since: string, now: number = Date.now()): string {
  const seconds = Math.max(0, Math.round((now - new Date(since).getTime()) / SECOND_MS))
  if (seconds < MINUTE_SECONDS) return `${seconds} s`
  return `${Math.round(seconds / MINUTE_SECONDS)} min`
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

const PERSONAL_DATA_LABELS: Record<string, string> = {
  CREDIT_DEBIT_CARD_NUMBER: 'card number',
  CREDIT_DEBIT_CARD_CVV: 'card code',
  US_SOCIAL_SECURITY_NUMBER: 'SSN',
  US_BANK_ACCOUNT_NUMBER: 'account number',
  EMAIL: 'email',
  PHONE: 'phone number',
  NAME: 'name',
  ADDRESS: 'address',
  PIN: 'PIN',
  PASSWORD: 'password',
}

export const dataName = (type: string) =>
  PERSONAL_DATA_LABELS[type] ?? type.toLowerCase().replaceAll('_', ' ')
