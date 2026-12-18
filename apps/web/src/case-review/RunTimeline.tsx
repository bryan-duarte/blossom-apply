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

type Step = { event: RunEvent; times: number }

// The assistant can repeat a step, such as a search. One line per run of the same step is enough.
function collapse(events: RunEvent[]): Step[] {
  const steps: Step[] = []
  for (const event of events) {
    const last = steps.at(-1)
    if (last && last.event.title === event.title) last.times += 1
    else steps.push({ event, times: 1 })
  }
  return steps
}

export function RunTimeline({ run }: { run: RunSummary }) {
  const events = useQuery(runEventsQuery(run.id)).data ?? []
  const steps = collapse(events.filter((event) => VISIBLE_TYPES.has(event.type)))
  const pending = run.is_active ? events.findLast((event) => event.type === 'tool_called') : null
  const totals = usage(events)

  return (
    <div className="grid gap-4">
      <ol className="grid gap-x-6 gap-y-2.5" aria-live="polite">
        {steps.map(({ event, times }) => {
          const isLast = event.type === 'run_finished'
          return (
            <li key={event.id} className="slide-up flex items-center gap-3 text-sm">
              <span
                className={`grid size-5 flex-none place-items-center rounded-full ${
                  isLast ? 'bg-navy text-white' : 'bg-clay text-navy'
                }`}
              >
                <Icon name="check" size={12} strokeWidth={3} />
              </span>
              <span className={isLast ? 'font-semibold' : ''}>{event.title}</span>
              {times > 1 && (
                <span className="rounded-full bg-clay px-2 text-xs leading-5 font-medium text-steel tabular-nums">
                  {t('run.times').replace('{count}', String(times))}
                </span>
              )}
            </li>
          )
        })}
        {pending && (
          <li className="flex items-center gap-3 text-sm text-steel">
            <span className="size-5 flex-none animate-pulse rounded-full border-[1.5px] border-navy" />
            {pending.title}
          </li>
        )}
      </ol>
      {totals.calls > 0 && (
        <p className="flex items-center gap-1.5 border-t border-sand pt-3 text-[13px] text-steel">
          <Icon name="info" size={14} />
          {t('run.usage')
            .replace('{calls}', String(totals.calls))
            .replace('{input}', totals.inputTokens.toLocaleString('en-US'))
            .replace('{output}', totals.outputTokens.toLocaleString('en-US'))
            .replace('{seconds}', String(totals.seconds))}
        </p>
      )}
    </div>
  )
}
