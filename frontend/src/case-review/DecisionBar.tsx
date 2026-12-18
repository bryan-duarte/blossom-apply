import { useRef, useState } from 'react'
import { useActor } from '../shared/actor/context'
import { ApiError } from '../shared/api/http'
import { newIdempotencyKey } from '../shared/api/idempotency'
import type { DecisionCommand, RefundRequestView, RejectReason } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { useDecision } from './api'
import { money } from './labels'
import { RejectDialog } from './RejectDialog'

const HTTP_CONFLICT = 409
const HTTP_SERVER_ERROR = 500

function mayHaveBeenSaved(error: Error): boolean {
  return !(error instanceof ApiError) || error.status === 0 || error.status >= HTTP_SERVER_ERROR
}

type Props = { caseId: string; request: RefundRequestView; reply: string }

function primaryLabel(request: RefundRequestView, role: string): string {
  if (request.recommendation === 'decline') return t('decision.sendDecline')
  const sendsToSupervisor =
    request.requires_supervisor && request.status === 'pending_review' && role !== 'supervisor'
  if (sendsToSupervisor) return t('decision.toSupervisor')
  return t('decision.approveAmount').replace('{amount}', money(request.amount))
}

export function DecisionBar({ caseId, request, reply }: Props) {
  const { actor } = useActor()
  const decision = useDecision(caseId)
  const pendingKey = useRef<string | null>(null)
  const [rejecting, setRejecting] = useState(false)
  const [acknowledged, setAcknowledged] = useState(false)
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
        onSuccess: () => {
          pendingKey.current = null
          setRejecting(false)
        },
        onError: (error) => {
          if (!mayHaveBeenSaved(error)) pendingKey.current = null
        },
      },
    )
  }

  const approve = () =>
    send({ action: 'approve', final_reply: reply, acknowledged_rule_change: acknowledged })
  const reject = (reason: RejectReason, note: string) =>
    send({ action: 'reject', final_reply: reply, reason_code: reason, note: note || undefined })

  const isConflict = decision.error instanceof ApiError && decision.error.status === HTTP_CONFLICT

  return (
    <footer className="sticky bottom-0 space-y-3 border-t border-navy/10 bg-white px-6 py-4">
      {request.rules_changed_since && (
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={acknowledged}
            onChange={(event) => setAcknowledged(event.target.checked)}
            className="accent-navy"
          />
          {t('decision.acknowledgeRules')}
        </label>
      )}
      {decision.data && (
        <p role="status" className="text-sm text-success">
          {decision.data.message}
        </p>
      )}
      {isConflict ? (
        <p role="alert" className="text-sm text-error">
          {t('decision.conflict')}
        </p>
      ) : (
        decision.error && <ErrorNotice error={decision.error} />
      )}
      <div className="flex items-center justify-between gap-3">
        <Button
          variant="quiet"
          disabled={decision.isPending || !hasReply}
          onClick={() => setRejecting(true)}
        >
          {t('decision.reject')}
        </Button>
        <Button
          variant="primary"
          pending={decision.isPending}
          disabled={needsAcknowledgement || !hasReply}
          onClick={approve}
        >
          {primaryLabel(request, actor.role)}
        </Button>
      </div>
      {rejecting && (
        <RejectDialog
          pending={decision.isPending}
          onReject={reject}
          onClose={() => setRejecting(false)}
        />
      )}
    </footer>
  )
}
