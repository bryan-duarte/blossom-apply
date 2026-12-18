import { useRef, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ApiError } from '../shared/api/http'
import { newIdempotencyKey } from '../shared/api/idempotency'
import type { DecisionCommand, RefundRequestView, RejectReason } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { meQuery } from '../shared/staff/api'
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
  const actor = useQuery(meQuery).data?.role ?? 'luis'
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
    <div className="grid gap-3 border-t border-white/15 pt-4">
      {request.rules_changed_since && (
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={acknowledged}
            onChange={(event) => setAcknowledged(event.target.checked)}
            className="size-4 accent-white"
          />
          {t('decision.acknowledgeRules')}
        </label>
      )}
      {decision.data && (
        <p role="status" className="text-sm font-semibold">
          {decision.data.message}
        </p>
      )}
      {isConflict ? (
        <p role="alert" className="rounded-xl bg-white px-4 py-3 text-sm text-error">
          {t('decision.conflict')}
        </p>
      ) : (
        decision.error && (
          <div className="rounded-xl bg-white">
            <ErrorNotice error={decision.error} />
          </div>
        )
      )}
      <div className="flex flex-wrap items-center gap-3">
        <Button
          variant={request.recommendation === 'decline' ? 'inverse' : 'accent'}
          pending={decision.isPending}
          disabled={needsAcknowledgement || !hasReply}
          onClick={approve}
        >
          {primaryLabel(request, actor)}
        </Button>
        <Button
          variant="outlineInverse"
          disabled={decision.isPending || !hasReply}
          onClick={() => setRejecting(true)}
        >
          {t('decision.reject')}
        </Button>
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
