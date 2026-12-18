import { useQuery } from '@tanstack/react-query'
import { Link } from '@tanstack/react-router'
import type { CaseDetail, CaseStatus } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { caseQuery, useRunAgain } from './api'
import { money, postedBeforeDeposit, STATUS_LABELS, waitingFor } from './labels'
import { RuleChecklist } from './RuleChecklist'
import { RunTimeline } from './RunTimeline'
import { useRunEvents } from './useRunEvents'

const NEEDS_ATTENTION: CaseStatus[] = ['manual_review', 'blocked', 'needs_triage']
const CAN_RUN_AGAIN: CaseStatus[] = ['manual_review', 'blocked', 'needs_triage', 'ready']

export function CasePage({ caseId }: { caseId: string }) {
  const detail = useQuery(caseQuery(caseId))
  useRunEvents(caseId, detail.data?.latest_run?.id)

  if (detail.isPending) {
    return (
      <div aria-hidden className="space-y-4">
        <div className="h-8 w-1/2 animate-pulse rounded bg-navy/10" />
        <div className="h-32 animate-pulse rounded-lg bg-navy/5" />
        <div className="h-48 animate-pulse rounded-lg bg-navy/5" />
      </div>
    )
  }
  if (detail.isError) return <ErrorNotice error={detail.error} />
  return <CaseView detail={detail.data} />
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="space-y-3 border-b border-navy/10 px-6 py-5 last:border-b-0">
      <h2 className="text-xs font-semibold tracking-wide text-navy/50 uppercase">{title}</h2>
      {children}
    </section>
  )
}

function CaseView({ detail }: { detail: CaseDetail }) {
  const request = detail.refund_request
  const run = detail.latest_run
  return (
    <article className="fade-in space-y-4">
      <header className="flex flex-wrap items-baseline justify-between gap-2">
        <div className="flex items-baseline gap-3">
          <Link to="/luis" className="text-sm text-navy/60 hover:text-navy">
            ← {t('case.back')}
          </Link>
          <h1 className="text-xl font-semibold">{detail.subject}</h1>
          <span className="text-sm text-navy/60">{detail.member_label}</span>
        </div>
        <span className="text-sm text-navy/60">
          {STATUS_LABELS[detail.status]} · {t('case.waiting')} {waitingFor(detail.waiting_since)}
        </span>
      </header>
      {NEEDS_ATTENTION.includes(detail.status) && <AttentionBanner detail={detail} />}
      <div className="rounded-lg border border-navy/10 bg-white">
        <Section title={t('case.asked')}>
          <p className="leading-relaxed">
            {detail.masked_message ? `"${detail.masked_message}"` : t('case.messageHidden')}
          </p>
        </Section>
        <Section title={t('case.found')}>
          {request ? (
            <div className="space-y-1">
              <p className="font-medium">
                {request.recommendation === 'refund'
                  ? t('case.recommendRefund').replace('{amount}', money(request.amount))
                  : t('case.recommendDecline')}
              </p>
              <p className="text-navy/80">{request.summary}</p>
              {postedBeforeDeposit(request.timeline) && (
                <p className="text-sm text-navy/60">{t('case.postedBefore')}</p>
              )}
            </div>
          ) : (
            <p className="text-navy/60">
              {run?.is_active ? t('case.working') : t('case.noRequest')}
            </p>
          )}
          {run && <RunTimeline key={run.id} run={run} />}
        </Section>
        {request && (
          <Section title={t('case.why').replace('{version}', String(request.rules_version))}>
            {request.rules_changed_since && (
              <p className="rounded-md bg-terracotta/10 px-3 py-2 text-sm">
                {t('case.rulesChanged')}
              </p>
            )}
            <RuleChecklist request={request} />
            {request.citations.length > 0 && (
              <ul className="space-y-2 pt-2">
                {request.citations.map((citation) => (
                  <li key={citation.chunk_id} className="border-l-2 border-terracotta pl-3 text-sm">
                    <q className="italic">{citation.quote}</q>
                    <span className="block text-xs text-navy/60">
                      {citation.document_title} · {citation.heading}
                    </span>
                  </li>
                ))}
              </ul>
            )}
            {request.checks
              .filter((check) => check.effect !== 'pass' && check.message)
              .map((check) => (
                <p key={check.check_id} className="text-sm text-navy/60">
                  {check.message}
                </p>
              ))}
          </Section>
        )}
      </div>
    </article>
  )
}

function AttentionBanner({ detail }: { detail: CaseDetail }) {
  const runAgain = useRunAgain(detail.id)
  const canRun = CAN_RUN_AGAIN.includes(detail.status) && !detail.latest_run?.is_active
  return (
    <div
      role="status"
      className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-terracotta/40 bg-terracotta/10 px-4 py-3"
    >
      <p className="text-sm">{detail.attention_reason ?? t('case.needsPerson')}</p>
      {canRun && (
        <Button pending={runAgain.isPending} onClick={() => runAgain.mutate()}>
          {t('case.runAgain')}
        </Button>
      )}
      {runAgain.error && <ErrorNotice error={runAgain.error} />}
    </div>
  )
}
