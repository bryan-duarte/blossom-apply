import { useQuery } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import type { CaseDetail, CaseStatus, DecisionView, RefundRequestView } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { meQuery } from '../shared/staff/api'
import { Badge } from '../shared/ui/Badge'
import { Button } from '../shared/ui/Button'
import { Card } from '../shared/ui/Card'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { AgentChat } from './AgentChat'
import { caseQuery, useRunAgain } from './api'
import { DecisionBar } from './DecisionBar'
import { TransactionList } from './EvidencePanel'
import { canDecide, money, STATUS_LABELS, STATUS_TONES, waitingFor } from './labels'
import { MessageCard } from './MessageCard'
import { ReplyEditor } from './ReplyEditor'
import { RuleChecklist } from './RuleChecklist'
import { RunTimeline } from './RunTimeline'
import { useRunEvents } from './useRunEvents'

const NEEDS_ATTENTION: CaseStatus[] = ['manual_review', 'blocked', 'needs_triage', 'ready']
const DECIDED: CaseStatus[] = ['refund_pending', 'resolved']
const PERCENT = 100

export function CasePage({ caseId }: { caseId: string }) {
  const detail = useQuery(caseQuery(caseId))
  useRunEvents(caseId, detail.data?.latest_run?.id)

  if (detail.isPending) {
    return (
      <div aria-hidden className="space-y-4 p-6">
        <div className="h-9 w-1/2 animate-pulse rounded-xl bg-white/70" />
        <div className="h-44 animate-pulse rounded-3xl bg-white/70" />
        <div className="h-64 animate-pulse rounded-3xl bg-white/70" />
      </div>
    )
  }
  if (detail.isError) {
    return (
      <div className="p-6">
        <ErrorNotice error={detail.error} />
      </div>
    )
  }
  return <CaseView detail={detail.data} />
}

function CaseView({ detail }: { detail: CaseDetail }) {
  const request = isClosed(detail.refund_request) ? null : detail.refund_request
  const run = detail.latest_run
  return (
    <article className="fade-in grid gap-4 p-4 sm:p-6">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-[28px] leading-tight font-semibold tracking-[-0.04em] sm:text-[32px]">
            {detail.subject}
          </h1>
          <p className="mt-1 text-sm text-steel">
            {detail.member_label} · {t('case.waiting')} {waitingFor(detail.waiting_since)}
          </p>
        </div>
        <span className="rounded-xl bg-white">
          <Badge tone={STATUS_TONES[detail.status]}>{STATUS_LABELS[detail.status]}</Badge>
        </span>
      </header>
      {request ? (
        <RequestView key={`${request.id}-${request.version}`} detail={detail} request={request} />
      ) : (
        <>
          <StatusPanel detail={detail} />
          <MessageCard detail={detail} />
        </>
      )}
      {run && (
        <Card title={t('case.steps')}>
          <RunTimeline key={run.id} run={run} />
        </Card>
      )}
      <Card title={t('chat.title')}>
        <AgentChat detail={detail} />
      </Card>
      {detail.decisions.length > 0 && <History decisions={detail.decisions} />}
    </article>
  )
}

// A rejected or replaced request is history: the case needs a new decision path.
function isClosed(request: RefundRequestView | null): boolean {
  return request?.status === 'rejected' || request?.status === 'superseded'
}

function StatusPanel({ detail }: { detail: CaseDetail }) {
  const runAgain = useRunAgain(detail.id)
  const isWorking = detail.latest_run?.is_active ?? false
  if (isWorking || !NEEDS_ATTENTION.includes(detail.status)) {
    return (
      <section className="rounded-[28px] border border-sand bg-white p-6 sm:p-7" role="status">
        <p className="text-sm font-semibold text-terracotta">{t('case.working')}</p>
        <p className="mt-1 mb-4 text-steel">{t('case.workingHint')}</p>
        <div aria-hidden className="space-y-2.5">
          {['w-4/5', 'w-3/5', 'w-2/3'].map((width) => (
            <div key={width} className={`h-3.5 animate-pulse rounded-lg bg-clay ${width}`} />
          ))}
        </div>
      </section>
    )
  }
  return (
    <section className="grid gap-4 rounded-[28px] border border-sand bg-white p-6 sm:p-7">
      <p className="text-sm font-semibold text-terracotta">{t('case.whyPerson')}</p>
      <p className="text-[19px] leading-snug font-semibold tracking-[-0.02em]">
        {detail.attention_reason ?? t('case.needsPerson')}
      </p>
      <div>
        <Button variant="primary" pending={runAgain.isPending} onClick={() => runAgain.mutate()}>
          {t('case.runAgain')}
        </Button>
      </div>
      {runAgain.error && <ErrorNotice error={runAgain.error} />}
    </section>
  )
}

function RequestView({ detail, request }: { detail: CaseDetail; request: RefundRequestView }) {
  const me = useQuery(meQuery)
  const [reply, setReply] = useState(request.final_reply ?? request.draft_reply)
  const mayDecide = me.data ? canDecide(me.data.role, request) : false
  const isDone = DECIDED.includes(detail.status)
  return (
    <>
      <Recommendation
        request={request}
        note={isDone ? decidedNote(detail.decisions) : decisionNote(request, mayDecide)}
      >
        {mayDecide && <DecisionBar caseId={detail.id} request={request} reply={reply} />}
      </Recommendation>
      <MessageCard detail={detail} />
      <Card
        title={t('case.rules')}
        aside={
          <span className="text-sm text-steel">
            {t('case.rulesVersion').replace('{version}', String(request.rules_version))}
          </span>
        }
      >
        {request.rules_changed_since && (
          <p className="mb-3 rounded-xl bg-clay px-4 py-3 text-sm">{t('case.rulesChanged')}</p>
        )}
        <RuleChecklist request={request} />
      </Card>
      <Card title={t('case.transactions')}>
        <TransactionList entries={request.timeline} />
      </Card>
      <Card title={t('case.reply')}>
        <ReplyEditor
          draft={request.draft_reply}
          value={reply}
          onChange={setReply}
          readOnly={!mayDecide}
        />
      </Card>
      {request.citations.length > 0 && (
        <Card title={t('case.policy')}>
          <ul className="space-y-4">
            {request.citations.map((citation) => (
              <li key={citation.chunk_id} className="border-l-[3px] border-sand pl-4">
                <p>{citation.quote}</p>
                <p className="mt-1 text-[13px] text-steel">
                  {citation.document_title}, {citation.heading}
                </p>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </>
  )
}

type RecommendationProps = {
  request: RefundRequestView
  note: string
  children: ReactNode
}

function Recommendation({ request, note, children }: RecommendationProps) {
  const isRefund = request.recommendation === 'refund'
  const percent = Math.round(request.agent_confidence * PERCENT)
  return (
    <section className="grid gap-4 rounded-[28px] bg-navy p-6 text-white sm:p-7">
      <p className="text-sm font-semibold text-terracotta">{t('case.recommends')}</p>
      <h2 className="text-[26px] leading-tight font-semibold tracking-[-0.03em] sm:text-[30px]">
        {isRefund
          ? t('case.recommendRefund').replace('{amount}', money(request.amount))
          : t('case.recommendDecline')}
      </h2>
      <p className="max-w-[68ch] text-white/85">{request.summary}</p>
      <div className="flex items-center gap-3 text-sm">
        <span className="h-1.5 flex-1 overflow-hidden rounded-full bg-white/20">
          <span className="block h-full rounded-full bg-white" style={{ width: `${percent}%` }} />
        </span>
        <span>{t('case.sure').replace('{percent}', String(percent))}</span>
      </div>
      <p className="text-sm text-white/80">{note}</p>
      {children}
    </section>
  )
}

function decisionNote(request: RefundRequestView, mayDecide: boolean): string {
  if (!mayDecide && request.status === 'awaiting_supervisor') return t('case.waitingAdmin')
  if (request.recommendation === 'decline') return t('case.declineNote')
  if (request.requires_supervisor && request.status === 'pending_review') {
    return t('case.adminNote')
  }
  return t('case.approveNote').replace('{amount}', money(request.amount))
}

function decidedNote(decisions: DecisionView[]): string {
  const last = decisions.at(-1)
  if (!last) return t('case.done')
  return t('case.decided')
    .replace('{action}', ACTION_LABELS[last.action])
    .replace('{role}', ROLE_LABELS[last.actor_role])
}

const ACTION_LABELS: Record<DecisionView['action'], string> = {
  approve: t('history.approved'),
  reject: t('history.rejected'),
}

const ROLE_LABELS: Record<DecisionView['actor_role'], string> = {
  member: t('actor.member'),
  luis: t('actor.luis'),
  supervisor: t('actor.supervisor'),
  system: t('actor.system'),
}

function History({ decisions }: { decisions: DecisionView[] }) {
  return (
    <Card title={t('case.history')}>
      <ul className="space-y-2 text-sm">
        {decisions.map((decision) => (
          <li key={decision.id}>
            <span className="font-semibold">{ACTION_LABELS[decision.action]}</span> ·{' '}
            {ROLE_LABELS[decision.actor_role]}
            {decision.reply_edited ? ` · ${t('history.edited')}` : ''}
            {decision.note ? ` · "${decision.note}"` : ''}
          </li>
        ))}
      </ul>
    </Card>
  )
}
