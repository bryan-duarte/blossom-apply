import { useQuery } from '@tanstack/react-query'
import type { RunEvent, RunSummary } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Icon } from '../shared/ui/Icon'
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
  const steps = events.filter((event) => VISIBLE_TYPES.has(event.type))
  const pending = run.is_active ? events.findLast((event) => event.type === 'tool_called') : null
  const totals = usage(events)

  return (
    <div className="space-y-3">
      <ol className="space-y-2" aria-live="polite">
        {steps.map((event) => (
          <li key={event.id} className="slide-up flex items-center gap-3 text-sm">
            <span className="grid size-5 flex-none place-items-center rounded-full bg-navy text-white">
              <Icon name="check" size={12} strokeWidth={3} />
            </span>
            <span className={event.type === 'run_finished' ? 'font-semibold' : ''}>
              {event.title}
            </span>
          </li>
        ))}
        {pending && (
          <li className="flex items-center gap-3 text-sm text-steel">
            <span className="size-5 flex-none animate-pulse rounded-full border-[1.5px] border-navy" />
            {pending.title}
          </li>
        )}
      </ol>
      {totals.calls > 0 && (
        <p className="text-[13px] text-steel">
          {t('run.usage')
            .replace('{calls}', String(totals.calls))
            .replace('{input}', totals.inputTokens.toLocaleString('en-US'))
            .replace('{output}', totals.outputTokens.toLocaleString('en-US'))
            .replace('{seconds}', String(totals.seconds))}{' '}
          {t('run.readOnly')}
        </p>
      )}
    </div>
  )
}
