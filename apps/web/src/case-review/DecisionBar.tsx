import { useRef, useState } from 'react'
import { ApiError } from '../shared/api/http'
import { newIdempotencyKey } from '../shared/api/idempotency'
import type { DecisionCommand, RefundRequestView, RejectReason } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { useNudge } from '../shared/test-mode/nudge-context'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { useDecision } from './api'
import { money } from './labels'
import { RejectDialog } from './RejectDialog'

const HTTP_CONFLICT = 409
const EVAL_NOTE_MAX = 500
const HTTP_SERVER_ERROR = 500

function mayHaveBeenSaved(error: Error): boolean {
  return !(error instanceof ApiError) || error.status === 0 || error.status >= HTTP_SERVER_ERROR
}

type Props = { caseId: string; request: RefundRequestView; reply: string }

type PrimaryAction = 'decline' | 'escalate' | 'approve'

function primaryAction(request: RefundRequestView): PrimaryAction {
  if (request.recommendation === 'decline') return 'decline'
  // Over the limit, the first approval only sends it on: a different admin approves next.
  const sendsToSupervisor = request.requires_supervisor && request.status === 'pending_review'
  return sendsToSupervisor ? 'escalate' : 'approve'
}

const PRIMARY_ICONS: Record<PrimaryAction, IconName> = {
  decline: 'send',
  escalate: 'up',
  approve: 'check',
}

function primaryLabel(action: PrimaryAction, amount: string): string {
  if (action === 'decline') return t('decision.sendDecline')
  if (action === 'escalate') return t('decision.toSupervisor')
  return t('decision.approveAmount').replace('{amount}', money(amount))
}

export function DecisionBar({ caseId, request, reply }: Props) {
  const action = primaryAction(request)
  const decision = useDecision(caseId)
  const { setNudge } = useNudge()
  const pendingKey = useRef<string | null>(null)
  const [rejecting, setRejecting] = useState(false)
  const [acknowledged, setAcknowledged] = useState(false)
  const [evalNote, setEvalNote] = useState('')
  const replyEdited = reply.trim() !== (request.final_reply ?? request.draft_reply).trim()
  const needsAcknowledgement = request.rules_changed_since && !acknowledged
  const hasReply = reply.trim().length > 0

  const send = (body: Omit<DecisionCommand, 'request_id' | 'expected_version'>) => {
    pendingKey.current ??= newIdempotencyKey()
    decision.mutate(
      {
        idempotencyKey: pendingKey.current,
        body: { ...body, request_id: request.id, expected_version: request.version },
      },
      {
        onSuccess: (result) => {
          pendingKey.current = null
          setRejecting(false)
          setNudge(
            result.case_status === 'awaiting_supervisor'
              ? {
                  text: t('test.nudgeEscalated'),
                  role: 'supervisor',
                  path: `/luis/cases/${caseId}`,
                }
              : { text: t('test.nudgeDecided'), role: 'member', path: '/ana/requests' },
          )
        },
        onError: (error) => {
          if (!mayHaveBeenSaved(error)) pendingKey.current = null
        },
      },
    )
  }

  const approve = () =>
    send({
      action: 'approve',
      final_reply: reply,
      acknowledged_rule_change: acknowledged,
      eval_note: (replyEdited && evalNote.trim()) || undefined,
    })
  const reject = (reason: RejectReason, note: string, rejectEvalNote: string) =>
    send({
      action: 'reject',
      final_reply: reply,
      reason_code: reason,
      note: note || undefined,
      eval_note: rejectEvalNote || undefined,
    })

  const isConflict = decision.error instanceof ApiError && decision.error.status === HTTP_CONFLICT

  return (
    <div className="grid gap-3">
      {request.rules_changed_since && (
        <label className="flex min-h-9 items-center gap-2.5 rounded-xl bg-clay px-3 py-2 text-sm">
          <input
            type="checkbox"
            checked={acknowledged}
            onChange={(event) => setAcknowledged(event.target.checked)}
            className="size-4 flex-none accent-navy"
          />
          {t('decision.acknowledgeRules')}
        </label>
      )}
      {replyEdited && (
        <label className="grid gap-1.5 text-sm">
          <span className="font-semibold">{t('evalNote.label')}</span>
          <span className="text-steel">{t('evalNote.hint')}</span>
          <textarea
            value={evalNote}
            maxLength={EVAL_NOTE_MAX}
            rows={2}
            onChange={(event) => setEvalNote(event.target.value)}
            className="w-full rounded-xl border border-fog bg-white px-4 py-3 text-base hover:border-steel focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy"
          />
        </label>
      )}
      {decision.data && (
        <p role="status" className="flex items-center gap-2 text-sm font-semibold text-success">
          <Icon name="check" size={16} strokeWidth={2.4} />
          {decision.data.message}
        </p>
      )}
      {isConflict ? (
        <p role="alert" className="rounded-xl bg-error/10 px-4 py-3 text-sm text-error">
          {t('decision.conflict')}
        </p>
      ) : (
        decision.error && <ErrorNotice error={decision.error} />
      )}
      <div className="grid gap-2">
        <Button
          variant={request.recommendation === 'decline' ? 'primary' : 'accent'}
          pending={decision.isPending}
          disabled={needsAcknowledgement || !hasReply}
          onClick={approve}
        >
          <Icon name={PRIMARY_ICONS[action]} size={17} strokeWidth={2.2} />
          {primaryLabel(action, request.amount)}
        </Button>
        <Button
          variant="secondary"
          disabled={decision.isPending || !hasReply}
          onClick={() => setRejecting(true)}
        >
          <Icon name="x" size={17} />
          {t('decision.reject')}
        </Button>
        {!hasReply && <span className="text-sm text-steel">{t('decision.needsReply')}</span>}
      </div>
      {rejecting && (
        <RejectDialog
          pending={decision.isPending}
          onReject={reject}
          onClose={() => setRejecting(false)}
        />
      )}
    </div>
  )
}
