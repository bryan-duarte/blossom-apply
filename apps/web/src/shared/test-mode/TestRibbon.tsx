import { useQuery } from '@tanstack/react-query'
import { useRouter } from '@tanstack/react-router'
import { useEffect, useRef } from 'react'
import { countInView } from '../../case-review/search'
import { useActor } from '../actor/context'
import { ACTORS, tabUrlFor, type ActorRole } from '../actor/store'
import { api } from '../api/http'
import { healthQuery } from '../api/health'
import type { CasePage } from '../api/types'
import { shortDay } from '../format'
import { t } from '../i18n/t'
import { Icon } from '../ui/Icon'
import { useDraft } from './draft-context'
import { useNudge } from './nudge-context'
import { ALERT_KINDS, SAMPLES } from './samples'

const PERSONAS = Object.values(ACTORS)
const COUNTS_POLL_MS = 3000

// What waits for each staff persona, read as a reviewer so it works from Ana's screen too.
const staffCountsQuery = {
  queryKey: ['test-ribbon', 'counts'] as const,
  queryFn: () => api<CasePage>('/cases', { actor: ACTORS.luis }),
  refetchInterval: COUNTS_POLL_MS,
}

const STEPS: { role: ActorRole; label: string }[] = [
  { role: 'member', label: t('test.step1') },
  { role: 'luis', label: t('test.step2') },
  { role: 'supervisor', label: t('test.step3') },
]

// Test controls for people who try the demo. They are not part of the product.
export function TestRibbon() {
  const { actor, switchTo } = useActor()
  const draft = useDraft()
  const { nudge, setNudge } = useNudge()
  const router = useRouter()
  const health = useQuery(healthQuery)
  const counts = useQuery(staffCountsQuery).data?.counts
  const showSamples = actor.role === 'member' && draft.isOpen
  const ribbon = useRef<HTMLDivElement>(null)

  const waiting: Record<ActorRole, number> = {
    member: 0,
    luis: counts ? countInView(counts, 'decide') : 0,
    supervisor: counts ? countInView(counts, 'supervisor') : 0,
  }
  const working = counts ? countInView(counts, 'working') : 0

  const become = (role: ActorRole, path?: string) => {
    if (nudge?.role === role) setNudge(null)
    switchTo(role)
    if (path) void router.navigate({ href: path })
  }

  // Overlays in the product start below the ribbon, so the ribbon stays usable.
  useEffect(() => {
    const element = ribbon.current
    if (!element) return
    const observer = new ResizeObserver(() =>
      document.documentElement.style.setProperty('--ribbon-height', `${element.offsetHeight}px`),
    )
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  return (
    <div ref={ribbon} className="test-ribbon sticky top-0 z-40 font-[system-ui] text-sm text-white">
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 px-4 py-2.5 sm:px-5">
        <span className="flex items-center gap-2">
          <span className="rounded-md bg-white px-2 py-0.5 font-bold text-test">
            {t('test.tag')}
          </span>
          <span className="text-test-muted">{t('test.note')}</span>
        </span>
        <div role="radiogroup" aria-label={t('test.actAs')} className="flex flex-wrap gap-2">
          {PERSONAS.map((persona) => {
            const selected = persona.role === actor.role
            const count = waiting[persona.role]
            return (
              <button
                key={persona.role}
                type="button"
                role="radio"
                aria-checked={selected}
                onClick={() => become(persona.role)}
                className={`flex min-h-9 items-center gap-2 rounded-full border px-4 font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white ${
                  selected
                    ? 'border-white bg-white text-test'
                    : 'border-test-line bg-test hover:border-test-muted'
                }`}
              >
                {persona.name}
                {count > 0 && (
                  <span
                    aria-label={t('test.waiting').replace('{count}', String(count))}
                    className={`min-w-5 rounded-full px-1.5 text-center text-xs leading-5 font-bold tabular-nums ${
                      selected ? 'bg-test text-white' : 'bg-white/15 text-white'
                    }`}
                  >
                    {count}
                  </span>
                )}
              </button>
            )
          })}
        </div>
        <span className="ml-auto flex items-center gap-2 text-test-muted" role="status">
          <span
            aria-hidden
            className={`size-2 rounded-full ${health.isSuccess ? 'bg-success' : 'bg-error'}`}
          />
          {health.isSuccess ? t('status.apiUp') : t('status.apiDown')}
        </span>
      </div>
      <ol
        aria-label={t('test.guide')}
        className="flex flex-wrap items-center gap-x-2 gap-y-1 border-t border-test-line px-4 py-2 sm:px-5"
      >
        <li className="mr-1 font-semibold text-test-muted">{t('test.guide')}</li>
        {STEPS.map((step, index) => {
          const current = step.role === actor.role
          const count = waiting[step.role]
          return (
            <li
              key={step.role}
              aria-current={current ? 'step' : undefined}
              className={`flex items-center gap-2 rounded-full px-3 py-1 ${
                current ? 'bg-white/10 text-white' : 'text-test-muted'
              }`}
            >
              <span
                className={`grid size-5 place-items-center rounded-full text-xs font-bold ${
                  current ? 'bg-white text-test' : 'border border-test-line'
                }`}
              >
                {index + 1}
              </span>
              {step.label}
              {count > 0 && (
                <span className="font-semibold text-white">
                  {t('test.waiting').replace('{count}', String(count))}
                </span>
              )}
              {step.role === 'luis' && working > 0 && (
                <span className="flex items-center gap-1.5 text-white">
                  <span aria-hidden className="size-1.5 animate-pulse rounded-full bg-white" />
                  {t('test.running')}
                </span>
              )}
            </li>
          )
        })}
      </ol>
      {nudge && (
        <div
          role="status"
          className="slide-up flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-test-line bg-white/5 px-4 py-2.5 sm:px-5"
        >
          <span className="flex items-center gap-2 font-semibold">
            <span aria-hidden className="size-2 animate-pulse rounded-full bg-terracotta" />
            {t('test.nextStep')}
          </span>
          <span className="flex-1">{nudge.text}</span>
          <span className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => become(nudge.role, nudge.path)}
              className="min-h-9 rounded-full bg-white px-4 font-semibold text-test focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            >
              {t('test.seeAs').replace('{name}', ACTORS[nudge.role].name)}
            </button>
            <a
              href={tabUrlFor(nudge.role, nudge.path)}
              target="_blank"
              rel="noreferrer"
              className="flex min-h-9 items-center rounded-full border border-test-line px-4 font-semibold hover:border-test-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            >
              {t('test.newTab').replace('{name}', ACTORS[nudge.role].name)}
            </a>
            <button
              type="button"
              aria-label={t('common.dismiss')}
              onClick={() => setNudge(null)}
              className="grid size-9 place-items-center rounded-full text-test-muted hover:text-white focus-visible:outline-2 focus-visible:outline-white"
            >
              <Icon name="x" size={16} />
            </button>
          </span>
        </div>
      )}
      {showSamples && (
        <div className="border-t border-test-line px-4 pt-2.5 pb-3 sm:px-5">
          <p className="mb-2 text-test-muted">{t('test.samples')}</p>
          <ul className="flex gap-2 overflow-x-auto pb-1">
            {SAMPLES.map((sample) => (
              <li key={sample.title} className="flex-none">
                <button
                  type="button"
                  onClick={() => {
                    draft.setText(sample.text)
                    draft.setFeeDate(sample.feeDate ?? null)
                  }}
                  className="grid w-60 gap-0.5 rounded-xl border border-test-line bg-test px-3 py-2.5 text-left transition-colors hover:border-test-muted focus-visible:outline-2 focus-visible:outline-white"
                >
                  <span className="font-semibold">{sample.title}</span>
                  <span
                    className={ALERT_KINDS.has(sample.kind) ? 'text-terracotta' : 'text-test-muted'}
                  >
                    {sample.kind}
                  </span>
                  <span className="line-clamp-2 text-white/85">{sample.text}</span>
                  {sample.feeDate && (
                    <span className="font-semibold text-white">
                      {t('test.sampleFee').replace('{date}', shortDay(sample.feeDate))}
                    </span>
                  )}
                  <span className="text-test-muted">{sample.expect}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
