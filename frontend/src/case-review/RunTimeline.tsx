import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import type { RunEvent, RunSummary } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { runEventsQuery } from './api'

const MILLISECONDS_PER_SECOND = 1000
const VISIBLE_TYPES = new Set(['run_started', 'step', 'tool_finished', 'run_finished'])

function usage(events: RunEvent[]) {
  const modelCalls = events.filter((event) => event.type === 'model_called')
  const total = (key: string) =>
    modelCalls.reduce((sum, event) => sum + Number(event.payload[key] ?? 0), 0)
  return {
    calls: modelCalls.length,
    inputTokens: total('input_tokens'),
    outputTokens: total('output_tokens'),
    seconds: Math.round(total('latency_ms') / MILLISECONDS_PER_SECOND),
  }
}

export function RunTimeline({ run }: { run: RunSummary }) {
  const events = useQuery(runEventsQuery(run.id)).data ?? []
  const [open, setOpen] = useState(run.is_active)
  const steps = events.filter((event) => VISIBLE_TYPES.has(event.type))
  const pending = run.is_active ? events.findLast((event) => event.type === 'tool_called') : null
  const totals = usage(events)

  return (
    <div className="space-y-2">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="text-sm text-navy/70 underline-offset-4 hover:text-navy hover:underline focus-visible:outline-2 focus-visible:outline-navy"
      >
        {open ? t('run.hideSteps') : t('run.showSteps')}
      </button>
      {open && (
        <ol className="space-y-1.5 border-l border-navy/15 pl-4" aria-live="polite">
          {steps.map((event) => (
            <li key={event.id} className="slide-up text-sm">
              <span className={event.type === 'run_finished' ? 'font-medium' : 'text-navy/80'}>
                {event.title}
              </span>
            </li>
          ))}
          {pending && (
            <li className="text-sm text-navy/60">
              <span className="mr-2 inline-block size-2 animate-pulse rounded-full bg-terracotta" />
              {pending.title}
            </li>
          )}
          {totals.calls > 0 && (
            <li className="pt-1 text-xs text-navy/50">
              {t('run.usage')
                .replace('{calls}', String(totals.calls))
                .replace('{input}', String(totals.inputTokens))
                .replace('{output}', String(totals.outputTokens))
                .replace('{seconds}', String(totals.seconds))}
            </li>
          )}
        </ol>
      )}
    </div>
  )
}
