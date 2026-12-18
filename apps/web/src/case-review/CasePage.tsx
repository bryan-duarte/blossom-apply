import { useQuery } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import type { CaseDetail, CaseStatus, DecisionView, RefundRequestView } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { meQuery } from '../shared/staff/api'
import { Badge } from '../shared/ui/Badge'
import { Button } from '../shared/ui/Button'
import { Card } from '../shared/ui/Card'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { Illustration } from '../shared/ui/Illustration'
import { AgentChat } from './AgentChat'
import { caseQuery, useRunAgain } from './api'
import { DecisionBar } from './DecisionBar'
import { TransactionList } from './EvidencePanel'
import { canDecide, money, STATUS_LABELS, STATUS_TONES, waitingFor } from './labels'
import { MessageCard } from './MessageCard'
import { ReplyEditor } from './ReplyEditor'
import { RuleChecklist } from './RuleChecklist'
import { RunDetails } from './RunDetails'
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
    <article className="fade-in grid gap-4 p-4 *:min-w-0 sm:p-6 min-[1360px]:grid-cols-[minmax(0,1fr)_400px] min-[1360px]:items-start min-[1760px]:grid-cols-[minmax(0,1fr)_440px]">
      <CaseHeader detail={detail} />
      <div className="grid min-w-0 gap-4 *:min-w-0">
        {request ? (
          <RequestView key={`${request.id}-${request.version}`} detail={detail} request={request} />
        ) : (
          <>
            <StatusPanel detail={detail} />
            <MessageCard detail={detail} />
          </>
        )}
      </div>
      <div className="grid min-w-0 gap-4 *:min-w-0">
        {run && (
          <Card
            title={run.is_active ? t('case.stepsLive') : t('case.steps')}
            icon="sparkles"
            description={t('run.readOnly')}
            aside={run.is_active && <Badge tone="working">{t('case.live')}</Badge>}
          >
            <RunTimeline key={run.id} run={run} />
            <RunDetails usage={detail.ai_usage} />
          </Card>
        )}
        <Card title={t('chat.title')} icon="message">
          <AgentChat detail={detail} />
        </Card>
        {detail.decisions.length > 0 && <History decisions={detail.decisions} />}
      </div>
    </article>
  )
}

const LANGUAGES = new Intl.DisplayNames(['en'], { type: 'language' })

function languageName(code: string | null): string | null {
  if (!code) return null
  try {
    return LANGUAGES.of(code) ?? null
  } catch {
    return null
  }
}

function CaseHeader({ detail }: { detail: CaseDetail }) {
  const language = languageName(detail.language)
  const meta: { icon: IconName; text: string }[] = [
    { icon: 'card', text: detail.member_label },
    { icon: 'clock', text: `${t('case.waiting')} ${waitingFor(detail.waiting_since)}` },
    ...(language ? [{ icon: 'globe' as const, text: language }] : []),
  ]
  return (
    <header className="flex flex-wrap items-start justify-between gap-3 min-[1360px]:col-span-2">
      <div className="grid min-w-0 gap-2">
        <h1 className="text-[26px] leading-tight font-semibold tracking-[-0.03em] sm:text-[30px]">
          {detail.subject}
        </h1>
        <ul className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-steel">
          {meta.map((item) => (
            <li key={item.icon} className="flex items-center gap-1.5">
              <Icon name={item.icon} size={15} />
              {item.text}
            </li>
          ))}
        </ul>
      </div>
      <span className="rounded-xl bg-white">
        <Badge tone={STATUS_TONES[detail.status]}>{STATUS_LABELS[detail.status]}</Badge>
      </span>
    </header>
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
      <section className="rounded-3xl border border-sand bg-white p-5 sm:p-6" role="status">
        <div className="flex items-center gap-4">
          <Illustration name="assistant-orb" size="xs" priority />
          <div className="grid gap-0.5">
            <p className="font-semibold">{t('case.working')}</p>
            <p className="text-sm text-steel">{t('case.workingHint')}</p>
          </div>
        </div>
        <div aria-hidden className="mt-5 space-y-2.5">
          <div className="h-8 w-1/2 animate-pulse rounded-xl bg-clay" />
          {['w-4/5', 'w-3/5', 'w-2/3'].map((width) => (
            <div key={width} className={`h-3 animate-pulse rounded-lg bg-clay ${width}`} />
          ))}
        </div>
      </section>
    )
  }
  return (
    <section className="grid gap-4 rounded-3xl border border-sand bg-white p-5 sm:p-6">
      <div className="flex items-start gap-3">
        {detail.status === 'blocked' ? (
          <Illustration name="guardrail-shield" size="xs" priority />
        ) : (
          <span className="grid size-8 flex-none place-items-center rounded-xl bg-error/10 text-error">
            <Icon name="alert" size={17} />
          </span>
        )}
        <div className="grid gap-1">
          <h2 className="text-sm font-medium text-steel">{t('case.whyPerson')}</h2>
          <p className="text-[19px] leading-snug font-semibold tracking-[-0.02em]">
            {detail.attention_reason ?? t('case.needsPerson')}
          </p>
          {detail.latest_run?.outcome_note && (
            <p className="max-w-[72ch] text-sm leading-relaxed text-steel">
              <span className="font-medium text-graphite">{t('case.assistantNote')}</span>{' '}
              {detail.latest_run.outcome_note}
            </p>
          )}
        </div>
      </div>
      <div
        className={`flex flex-wrap items-center gap-3 border-t border-sand pt-4 ${
          detail.status === 'blocked' ? 'sm:pl-[68px]' : 'sm:pl-11'
        }`}
      >
        <Button variant="primary" pending={runAgain.isPending} onClick={() => runAgain.mutate()}>
          <Icon name="refresh" size={17} />
          {t('case.runAgain')}
        </Button>
        <span className="text-sm text-steel">{t('case.runAgainHint')}</span>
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
        icon="list"
        description={t('case.rulesVersion').replace('{version}', String(request.rules_version))}
        aside={<PassedCount request={request} />}
      >
        {request.rules_changed_since && (
          <p className="mb-4 flex items-start gap-2 rounded-xl bg-clay px-4 py-3 text-sm">
            <Icon name="info" size={17} className="mt-px" />
            {t('case.rulesChanged')}
          </p>
        )}
        <RuleChecklist request={request} />
      </Card>
      <Card title={t('case.transactions')} icon="ledger" description={t('case.transactionsNote')}>
        <TransactionList entries={request.timeline} />
      </Card>
      <Card
        title={t('case.reply')}
        icon="send"
        description={mayDecide ? t('case.replyNote') : t('case.replyReadOnly')}
      >
        <ReplyEditor
          draft={request.draft_reply}
          value={reply}
          onChange={setReply}
          readOnly={!mayDecide}
        />
      </Card>
      {request.citations.length > 0 && (
        <Card title={t('case.policy')} icon="book" description={t('case.policyNote')}>
          <ul className="grid gap-2.5">
            {request.citations.map((citation) => (
              <li key={citation.chunk_id} className="rounded-2xl bg-clay/70 px-4 py-3.5">
                <blockquote className="leading-relaxed">{citation.quote}</blockquote>
                <p className="mt-2 flex items-center gap-1.5 text-[13px] text-steel">
                  <Icon name="file" size={14} />
                  {citation.document_title}
                  <Icon name="chevronRight" size={12} />
                  {citation.heading}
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
  const passed = request.rule_results.filter((check) => check.effect === 'pass').length
  const facts = [
    {
      label: t('case.factRules'),
      value: t('case.passedOf')
        .replace('{passed}', String(passed))
        .replace('{total}', String(request.rule_results.length)),
    },
    {
      label: t('case.factPastRefunds'),
      value: t('case.pastRefunds').replace(
        '{count}',
        String(request.standing.refunds_last_12_months),
      ),
    },
    {
      label: t('case.factApprover'),
      value: request.requires_supervisor ? t('role.supervisor') : t('role.luis'),
    },
  ]
  return (
    <section
      aria-labelledby="recommendation-title"
      className="grid gap-5 rounded-3xl bg-navy p-5 text-white sm:p-6"
    >
      <div className="grid gap-3">
        <h2
          id="recommendation-title"
          className="text-[28px] leading-tight font-semibold tracking-[-0.03em] sm:text-[32px]"
        >
          {isRefund
            ? t('case.recommendRefund').replace('{amount}', money(request.amount))
            : t('case.recommendDecline')}
        </h2>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-sm text-white/80">
          <span className="flex items-center gap-1.5">
            <Icon name="sparkles" size={16} className="text-terracotta" />
            {t('case.recommends')}
          </span>
          <span className="flex items-center gap-2">
            <span aria-hidden className="h-1.5 w-24 overflow-hidden rounded-full bg-white/20">
              <span
                className="block h-full rounded-full bg-white"
                style={{ width: `${percent}%` }}
              />
            </span>
            <span className="font-medium text-white tabular-nums">
              {t('case.sure').replace('{percent}', String(percent))}
            </span>
          </span>
        </div>
      </div>
      <dl className="grid divide-y divide-white/15 rounded-2xl bg-white/[0.06] sm:grid-cols-3 sm:divide-x sm:divide-y-0">
        {facts.map((fact) => (
          <div
            key={fact.label}
            className="flex items-baseline justify-between gap-3 px-4 py-3 sm:grid sm:gap-0.5"
          >
            <dt className="text-[13px] text-white/65">{fact.label}</dt>
            <dd className="font-semibold tabular-nums">{fact.value}</dd>
          </div>
        ))}
      </dl>
      <p className="max-w-[72ch] leading-relaxed text-white/85">{request.summary}</p>
      <p className="flex items-start gap-2 text-sm text-white/75">
        <Icon name="info" size={16} className="mt-0.5" />
        {note}
      </p>
      {children}
    </section>
  )
}

function PassedCount({ request }: { request: RefundRequestView }) {
  const total = request.rule_results.length
  const passed = request.rule_results.filter((check) => check.effect === 'pass').length
  const text = t('case.passedOf')
    .replace('{passed}', String(passed))
    .replace('{total}', String(total))
  return (
    <Badge
      tone={passed === total ? 'success' : 'neutral'}
      icon={passed === total ? 'check' : 'info'}
    >
      {text}
    </Badge>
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

const WHEN = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
})

function History({ decisions }: { decisions: DecisionView[] }) {
  return (
    <Card title={t('case.history')} icon="history">
      <ol className="grid gap-4">
        {decisions.map((decision) => {
          const approved = decision.action === 'approve'
          return (
            <li key={decision.id} className="grid grid-cols-[28px_minmax(0,1fr)] gap-3 text-sm">
              <span
                className={`grid size-7 place-items-center rounded-full ${
                  approved ? 'bg-success/10 text-success' : 'bg-error/10 text-error'
                }`}
              >
                <Icon name={approved ? 'check' : 'x'} size={14} strokeWidth={2.4} />
              </span>
              <div className="grid gap-0.5">
                <p>
                  <span className="font-semibold">{ACTION_LABELS[decision.action]}</span>{' '}
                  <span className="text-steel">
                    {t('history.by').replace('{role}', ROLE_LABELS[decision.actor_role])}
                  </span>
                </p>
                <p className="text-[13px] text-steel">
                  {WHEN.format(new Date(decision.created_at))}
                  {decision.reply_edited ? ` · ${t('history.edited')}` : ''}
                </p>
                {decision.note && (
                  <p className="mt-1 rounded-xl bg-clay px-3 py-2">{decision.note}</p>
                )}
              </div>
            </li>
          )
        })}
      </ol>
    </Card>
  )
}
