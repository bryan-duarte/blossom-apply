import { useQuery } from '@tanstack/react-query'
import { useId, useRef, useState, type KeyboardEvent, type ReactNode } from 'react'
import type { CaseDetail, CaseStatus, DecisionView, RefundRequestView } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { meQuery } from '../shared/staff/api'
import { Badge } from '../shared/ui/Badge'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { Illustration } from '../shared/ui/Illustration'
import { Section } from '../shared/ui/Section'
import { AgentChat } from './AgentChat'
import { caseQuery, useRunAgain } from './api'
import { DecisionBar } from './DecisionBar'
import { TransactionList } from './EvidencePanel'
import { FlowStrip } from './FlowStrip'
import { canDecide, elapsed, money, statusLabel, turnOf, TURN_TONES, waitingFor } from './labels'
import { MessageCard } from './MessageCard'
import { ReplyEditor } from './ReplyEditor'
import { RuleChecklist } from './RuleChecklist'
import { RunDetails } from './RunDetails'
import { RunTimeline } from './RunTimeline'
import { NextCaseLink } from './NextCaseLink'
import { useNow } from './useNow'
import { useRunEvents } from './useRunEvents'

const NEEDS_ATTENTION: CaseStatus[] = ['manual_review', 'blocked', 'needs_triage', 'ready']
const DECIDED: CaseStatus[] = ['refund_pending', 'resolved']
const PERCENT = 100

export function CasePage({ caseId }: { caseId: string }) {
  const detail = useQuery(caseQuery(caseId))
  useRunEvents(caseId, detail.data?.latest_run?.id)

  if (detail.isPending) {
    return (
      <div aria-hidden className="space-y-4 p-6 sm:p-8">
        <div className="h-9 w-1/2 animate-pulse rounded-xl bg-clay" />
        <div className="h-4 w-1/3 animate-pulse rounded-lg bg-clay" />
        <div className="h-64 animate-pulse rounded-3xl bg-clay/60" />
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
  return request ? (
    <RequestCase key={`${request.id}-${request.version}`} detail={detail} request={request} />
  ) : (
    <OpenCase detail={detail} />
  )
}

// Two regions only: the evidence on the left, the decision in one rail on the right.
type LayoutProps = { detail: CaseDetail; tabs: Tab[]; rail: ReactNode; railFooter?: ReactNode }

function CaseLayout({ detail, tabs, rail, railFooter }: LayoutProps) {
  const viewerRole = useQuery(meQuery).data?.role
  return (
    <article className="fade-in min-[1360px]:grid min-[1360px]:h-full min-[1360px]:grid-cols-[minmax(0,1fr)_400px]">
      <div className="min-w-0 min-[1360px]:overflow-auto">
        <div className="grid gap-6 px-5 pt-6 pb-10 sm:px-8">
          <CaseHeader detail={detail} />
          <FlowStrip detail={detail} viewerRole={viewerRole} />
          <CaseTabs tabs={tabs} />
        </div>
      </div>
      <aside
        aria-label={t('case.decisionRail')}
        className="flex min-w-0 flex-col border-sand max-[1359px]:border-t min-[1360px]:overflow-hidden min-[1360px]:border-l"
      >
        <div className="grid flex-1 content-start gap-6 px-5 py-6 sm:px-6 min-[1360px]:overflow-auto">
          {rail}
        </div>
        {railFooter && (
          <div className="grid gap-3 border-t border-sand bg-white px-5 py-4 sm:px-6">
            {railFooter}
          </div>
        )}
      </aside>
    </article>
  )
}

type Tab = { id: string; label: string; badge?: ReactNode; panel: ReactNode }

function CaseTabs({ tabs }: { tabs: Tab[] }) {
  const [current, setCurrent] = useState(tabs[0].id)
  const baseId = useId()
  const buttons = useRef<(HTMLButtonElement | null)[]>([])
  const index = Math.max(
    0,
    tabs.findIndex((tab) => tab.id === current),
  )
  const active = tabs[index]

  const move = (event: KeyboardEvent) => {
    const step = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0
    if (!step) return
    event.preventDefault()
    const next = (index + step + tabs.length) % tabs.length
    setCurrent(tabs[next].id)
    buttons.current[next]?.focus()
  }

  return (
    <div className="grid gap-6">
      <div
        role="tablist"
        aria-label={t('case.tabs')}
        onKeyDown={move}
        className="flex gap-5 overflow-x-auto border-b border-sand"
      >
        {tabs.map((tab, position) => {
          const selected = tab.id === active.id
          return (
            <button
              key={tab.id}
              ref={(node) => {
                buttons.current[position] = node
              }}
              type="button"
              role="tab"
              id={`${baseId}-${tab.id}-tab`}
              aria-selected={selected}
              aria-controls={`${baseId}-${tab.id}-panel`}
              tabIndex={selected ? 0 : -1}
              onClick={() => setCurrent(tab.id)}
              className={`-mb-px flex min-h-11 flex-none items-center gap-2 border-b-2 text-[15px] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-navy ${
                selected
                  ? 'border-navy font-semibold text-navy'
                  : 'border-transparent text-steel hover:text-navy'
              }`}
            >
              {tab.label}
              {tab.badge}
            </button>
          )
        })}
      </div>
      <div
        role="tabpanel"
        id={`${baseId}-${active.id}-panel`}
        aria-labelledby={`${baseId}-${active.id}-tab`}
        tabIndex={0}
        className="grid gap-10 focus-visible:outline-none"
      >
        {active.panel}
      </div>
    </div>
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
    <header className="grid min-w-0 gap-2">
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
    </header>
  )
}

// A rejected or replaced request is history: the case needs a new decision path.
function isClosed(request: RefundRequestView | null): boolean {
  return request?.status === 'rejected' || request?.status === 'superseded'
}

function assistantTab(detail: CaseDetail): Tab {
  const run = detail.latest_run
  return {
    id: 'assistant',
    label: t('case.tab.assistant'),
    badge: run?.is_active && <Badge tone="working">{t('case.live')}</Badge>,
    panel: (
      <>
        {run && (
          <Section
            title={run.is_active ? t('case.stepsLive') : t('case.steps')}
            description={t('run.readOnly')}
          >
            <RunTimeline key={run.id} run={run} />
            <RunDetails usage={detail.ai_usage} />
          </Section>
        )}
        <Section title={t('chat.title')}>
          <AgentChat detail={detail} />
        </Section>
        <History decisions={detail.decisions} />
      </>
    ),
  }
}

// No open request: the case needs a person, or the assistant still works on it.
function OpenCase({ detail }: { detail: CaseDetail }) {
  const tabs: Tab[] = [
    { id: 'overview', label: t('case.tab.overview'), panel: <MessageCard detail={detail} /> },
    assistantTab(detail),
  ]
  return <CaseLayout detail={detail} tabs={tabs} rail={<StatusPanel detail={detail} />} />
}

function StatusPanel({ detail }: { detail: CaseDetail }) {
  const runAgain = useRunAgain(detail.id)
  const viewerRole = useQuery(meQuery).data?.role
  const isWorking = detail.latest_run?.is_active ?? false
  const status = (
    <span className="justify-self-start">
      <Badge tone={TURN_TONES[turnOf(detail.status, viewerRole)]}>
        {statusLabel(detail.status, viewerRole)}
      </Badge>
    </span>
  )
  if (isWorking || !NEEDS_ATTENTION.includes(detail.status)) {
    return <RunningPanel detail={detail} status={status} />
  }
  return (
    <div className="grid gap-5">
      {status}
      <div className="grid gap-2">
        <h2 className="flex items-center gap-2 text-sm font-medium text-steel">
          <Icon name="alert" size={16} className="text-error" />
          {t('case.whyPerson')}
        </h2>
        <p className="text-[22px] leading-snug font-semibold tracking-[-0.02em]">
          {detail.attention_reason ?? t('case.needsPerson')}
        </p>
        {detail.latest_run?.outcome_note && (
          <p className="text-sm leading-relaxed text-steel">
            <span className="font-medium text-graphite">{t('case.assistantNote')}</span>{' '}
            {detail.latest_run.outcome_note}
          </p>
        )}
      </div>
      <div className="grid gap-2 border-t border-sand pt-5">
        <Button
          variant="primary"
          className="justify-self-start"
          pending={runAgain.isPending}
          onClick={() => runAgain.mutate()}
        >
          <Icon name="refresh" size={17} />
          {t('case.runAgain')}
        </Button>
        <p className="text-sm text-steel">{t('case.runAgainHint')}</p>
      </div>
      {runAgain.error && <ErrorNotice error={runAgain.error} />}
    </div>
  )
}

// While the checks or the assistant work: what runs now, each step so far, and that the
// person has nothing to do yet.
function RunningPanel({ detail, status }: { detail: CaseDetail; status: ReactNode }) {
  const run = detail.latest_run?.is_active ? detail.latest_run : null
  const now = useNow(run !== null)
  if (!run && turnOf(detail.status, undefined) === 'done') {
    return (
      <div className="grid gap-5">
        {status}
        <p className="text-[22px] leading-snug font-semibold tracking-[-0.02em]">
          {t('case.done')}
        </p>
      </div>
    )
  }
  const title =
    detail.status === 'screening'
      ? t('case.screeningTitle')
      : run
        ? t('case.runningTitle')
        : t('case.waitingRun')
  return (
    <div role="status" className="grid gap-5">
      {status}
      <div className="flex items-start gap-4">
        <Illustration name="assistant-orb" size="xs" priority />
        <div className="grid gap-1">
          <p className="text-[22px] leading-snug font-semibold tracking-[-0.02em]">{title}</p>
          {run && (
            <p className="text-sm text-steel tabular-nums">
              {t('case.runningSince').replace('{time}', elapsed(run.started_at, now))}
            </p>
          )}
        </div>
      </div>
      {run && (
        <div className="border-t border-sand pt-5">
          <RunTimeline key={run.id} run={run} />
        </div>
      )}
      <p className="border-t border-sand pt-4 text-sm leading-relaxed text-steel">
        {t('case.runningHint')}
      </p>
    </div>
  )
}

function RequestCase({ detail, request }: { detail: CaseDetail; request: RefundRequestView }) {
  const me = useQuery(meQuery)
  const viewerRole = me.data?.role
  const [reply, setReply] = useState(request.final_reply ?? request.draft_reply)
  const mayDecide = me.data ? canDecide(me.data.role, request) : false
  const isDone = DECIDED.includes(detail.status)
  const note = isDone ? decidedNote(detail.decisions) : decisionNote(request, mayDecide)
  const lastDecision = detail.decisions.at(-1)
  const decidedByViewer = !mayDecide && lastDecision?.actor_role === viewerRole

  const tabs: Tab[] = [
    {
      id: 'overview',
      label: t('case.tab.overview'),
      panel: (
        <>
          <MessageCard detail={detail} />
          <Section
            title={t('case.rules')}
            description={t('case.rulesVersion').replace('{version}', String(request.rules_version))}
            aside={<PassedCount request={request} />}
          >
            {request.rules_changed_since && (
              <p className="flex items-start gap-2 rounded-xl bg-clay px-4 py-3 text-sm">
                <Icon name="info" size={17} className="mt-px" />
                {t('case.rulesChanged')}
              </p>
            )}
            <RuleChecklist request={request} />
          </Section>
        </>
      ),
    },
    {
      id: 'transactions',
      label: t('case.tab.transactions'),
      panel: (
        <Section title={t('case.transactions')} description={t('case.transactionsNote')}>
          <TransactionList entries={request.timeline} />
        </Section>
      ),
    },
    {
      id: 'policy',
      label: t('case.tab.policy'),
      panel: (
        <Section title={t('case.policy')} description={t('case.policyNote')}>
          {request.citations.length === 0 ? (
            <p className="text-sm text-steel">{t('case.noPolicy')}</p>
          ) : (
            <ul className="grid divide-y divide-sand border-y border-sand">
              {request.citations.map((citation) => (
                <li key={citation.chunk_id} className="grid gap-2 py-4">
                  <blockquote className="max-w-[68ch] leading-relaxed">{citation.quote}</blockquote>
                  <p className="flex items-center gap-1.5 text-[13px] text-steel">
                    <Icon name="file" size={14} />
                    {citation.document_title}
                    <Icon name="chevronRight" size={12} />
                    {citation.heading}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </Section>
      ),
    },
    assistantTab(detail),
  ]

  const rail = (
    <>
      <Recommendation request={request} status={detail.status} viewerRole={viewerRole} />
      {(request.requires_supervisor || detail.decisions.length > 0) && (
        <ApprovalChain request={request} decisions={detail.decisions} viewerRole={viewerRole} />
      )}
      <Section
        title={t('case.reply')}
        description={mayDecide ? t('case.replyNote') : t('case.replyReadOnly')}
      >
        <ReplyEditor
          draft={request.draft_reply}
          value={reply}
          onChange={setReply}
          readOnly={!mayDecide}
        />
      </Section>
    </>
  )
  const footer =
    decidedByViewer && lastDecision ? (
      <DecisionDone detail={detail} request={request} decidedAt={lastDecision.created_at} />
    ) : (
      <>
        <p className="flex items-start gap-2 text-sm text-steel">
          <Icon name="info" size={16} className="mt-0.5 flex-none" />
          {note}
        </p>
        {mayDecide && <DecisionBar caseId={detail.id} request={request} reply={reply} />}
      </>
    )
  return <CaseLayout detail={detail} tabs={tabs} rail={rail} railFooter={footer} />
}

type RecommendationProps = {
  request: RefundRequestView
  status: CaseStatus
  viewerRole: string | undefined
}

function Recommendation({ request, status, viewerRole }: RecommendationProps) {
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
      value: request.requires_supervisor ? t('case.approverBoth') : t('role.luis'),
    },
  ]
  return (
    <section aria-labelledby="recommendation-title" className="grid gap-4">
      <span className="justify-self-start">
        <Badge tone={TURN_TONES[turnOf(status, viewerRole)]}>
          {statusLabel(status, viewerRole)}
        </Badge>
      </span>
      <div className="grid gap-2">
        <h2
          id="recommendation-title"
          className="text-[32px] leading-[1.1] font-semibold tracking-[-0.03em]"
        >
          {isRefund
            ? t('case.recommendRefund').replace('{amount}', money(request.amount))
            : t('case.recommendDecline')}
        </h2>
        <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-steel">
          <span className="flex items-center gap-1.5">
            <Icon name="sparkles" size={15} />
            {t('case.recommends')}
          </span>
          <span className="flex items-center gap-2">
            <span aria-hidden className="h-1.5 w-16 overflow-hidden rounded-full bg-sand">
              <span
                className="block h-full rounded-full bg-navy"
                style={{ width: `${percent}%` }}
              />
            </span>
            <span className="font-medium text-navy tabular-nums">
              {t('case.sure').replace('{percent}', String(percent))}
            </span>
          </span>
        </p>
      </div>
      <dl className="divide-y divide-sand border-y border-sand">
        {facts.map((fact) => (
          <div key={fact.label} className="flex items-baseline justify-between gap-3 py-2.5">
            <dt className="text-sm text-steel">{fact.label}</dt>
            <dd className="font-semibold tabular-nums">{fact.value}</dd>
          </div>
        ))}
      </dl>
      <p className="leading-relaxed text-graphite">{request.summary}</p>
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
    <Section title={t('case.history')}>
      {decisions.length === 0 ? (
        <p className="text-sm text-steel">{t('case.noHistory')}</p>
      ) : (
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
      )}
    </Section>
  )
}

type ChainStep = {
  key: string
  label: string
  meta: string
  state: 'done' | 'rejected' | 'you' | 'next'
}

// Who did what on this request, and who acts next. Each person sees the same chain.
function ApprovalChain({
  request,
  decisions,
  viewerRole,
}: {
  request: RefundRequestView
  decisions: DecisionView[]
  viewerRole: string | undefined
}) {
  const steps: ChainStep[] = [
    {
      key: 'assistant',
      label:
        request.recommendation === 'refund'
          ? t('chain.suggested').replace('{amount}', money(request.amount))
          : t('chain.suggestedDecline'),
      meta: WHEN.format(new Date(request.created_at)),
      state: 'done',
    },
    ...decisions.map((decision): ChainStep => {
      const approved = decision.action === 'approve'
      return {
        key: decision.id,
        label: t(approved ? 'chain.approved' : 'chain.rejected').replace(
          '{role}',
          ROLE_LABELS[decision.actor_role],
        ),
        meta: WHEN.format(new Date(decision.created_at)),
        state: approved ? 'done' : 'rejected',
      }
    }),
  ]
  if (request.status === 'pending_review') {
    const yours = viewerRole === 'luis'
    steps.push({
      key: 'reviewer',
      label: t('chain.reviewer'),
      meta: yours ? t('chain.you') : t('chain.next'),
      state: yours ? 'you' : 'next',
    })
  }
  if (
    request.requires_supervisor &&
    ['pending_review', 'awaiting_supervisor'].includes(request.status)
  ) {
    const yours = request.status === 'awaiting_supervisor' && viewerRole === 'supervisor'
    steps.push({
      key: 'admin',
      label: t('chain.admin'),
      meta: yours ? t('chain.you') : t('chain.next'),
      state: yours ? 'you' : 'next',
    })
  }
  return (
    <Section title={t('chain.title')}>
      <ol className="grid">
        {steps.map((step, index) => (
          <li key={step.key} className="grid grid-cols-[24px_minmax(0,1fr)_auto] gap-x-3">
            <span className="flex flex-col items-center">
              <span
                className={`grid size-6 flex-none place-items-center rounded-full ${CHAIN_DOT[step.state]}`}
              >
                {step.state === 'done' && <Icon name="check" size={13} strokeWidth={3} />}
                {step.state === 'rejected' && <Icon name="x" size={13} strokeWidth={3} />}
              </span>
              {index < steps.length - 1 && <span aria-hidden className="w-px flex-1 bg-sand" />}
            </span>
            <span
              className={`pb-4 text-sm ${
                step.state === 'you'
                  ? 'font-semibold text-navy'
                  : step.state === 'next'
                    ? 'text-steel'
                    : 'font-medium'
              }`}
            >
              {step.label}
            </span>
            <span className="text-[13px] text-steel tabular-nums">{step.meta}</span>
          </li>
        ))}
      </ol>
    </Section>
  )
}

const CHAIN_DOT: Record<ChainStep['state'], string> = {
  done: 'bg-success text-white',
  rejected: 'bg-error text-white',
  you: 'border-2 border-terracotta bg-white',
  next: 'border-2 border-sand bg-white',
}

const TIME = new Intl.DateTimeFormat('en-US', { hour: 'numeric', minute: '2-digit' })

// After this person decided: what the decision did, and the next case to open.
function DecisionDone({
  detail,
  request,
  decidedAt,
}: {
  detail: CaseDetail
  request: RefundRequestView
  decidedAt: string
}) {
  const amount = money(request.amount)
  const rejected = detail.decisions.at(-1)?.action === 'reject'
  let title = t('done.rejectedTitle')
  let body = t('done.rejectedBody')
  if (detail.status === 'awaiting_supervisor') {
    title = t('done.escalatedTitle')
    body = t('done.escalatedBody')
  } else if (!rejected && request.recommendation === 'decline') {
    title = t('flow.reply')
  } else if (!rejected && detail.status === 'refund_pending') {
    title = t('done.pendingTitle')
    body = t('done.pendingBody').replace('{amount}', amount)
  } else if (!rejected) {
    title = t('done.refundedTitle')
    body = t('done.refundedBody').replace('{amount}', amount)
  }
  return (
    <div className="grid gap-4">
      <div
        role="status"
        className="slide-up flex items-start gap-3 rounded-2xl bg-navy p-4 text-white"
      >
        <span className="grid size-8 flex-none place-items-center rounded-full bg-success">
          <Icon name="check" size={16} strokeWidth={2.6} />
        </span>
        <span className="grid gap-1">
          <span className="font-semibold">{title}</span>
          <span className="text-sm leading-relaxed text-white/80">{body}</span>
          <span className="text-[13px] text-white/60">
            {t('done.at').replace('{time}', TIME.format(new Date(decidedAt)))}
          </span>
        </span>
      </div>
      <NextCaseLink currentId={detail.id} />
    </div>
  )
}
