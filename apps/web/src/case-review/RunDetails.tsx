import { useState } from 'react'
import type { AiUsageLine, AiUsageSummary } from '../shared/api/types'
import { aiCost, duration } from '../shared/format'
import { t } from '../shared/i18n/t'
import { Badge } from '../shared/ui/Badge'
import { Icon } from '../shared/ui/Icon'

const count = (amount: number) => amount.toLocaleString('en-US')

function callCount(calls: number): string {
  return calls === 1 ? t('ai.oneCall') : t('ai.calls').replace('{calls}', count(calls))
}

function cacheLine(line: AiUsageLine): string | null {
  const usesCache = line.cache_read_tokens > 0 || line.cache_write_tokens > 0
  if (!usesCache) return null
  const cacheUse = t('ai.cache')
    .replace('{read}', count(line.cache_read_tokens))
    .replace('{written}', count(line.cache_write_tokens))
  return `${callCount(line.calls)} · ${cacheUse}`
}

function UsageRow({ line }: { line: AiUsageLine }) {
  const cache = cacheLine(line)
  return (
    <li className="grid gap-0.5 py-3 first:pt-0 last:pb-0">
      <div className="flex items-baseline justify-between gap-3">
        <span className="font-medium text-navy">{t(`ai.step.${line.step}`)}</span>
        <span className="font-medium text-navy tabular-nums">{aiCost(line.cost_usd)}</span>
      </div>
      <div className="flex flex-wrap items-center gap-x-1.5 gap-y-1 tabular-nums">
        <span>{line.model_label}</span>
        <span aria-hidden>·</span>
        <span>{t(`ai.provider.${line.provider}`)}</span>
        <span aria-hidden>·</span>
        <span>{duration(line.latency_ms)}</span>
        {line.calls > 1 && !cache && (
          <>
            <span aria-hidden>·</span>
            <span>{callCount(line.calls)}</span>
          </>
        )}
        {line.fallback_used && <Badge tone="outline">{t('ai.backupModel')}</Badge>}
      </div>
      {line.role && <p>{line.role}</p>}
      {cache && <p className="tabular-nums">{cache}</p>}
    </li>
  )
}

export function RunDetails({ usage }: { usage: AiUsageSummary }) {
  const [isOpen, setIsOpen] = useState(false)
  if (usage.calls === 0) return null
  const summary = t('ai.line')
    .replace('{cost}', aiCost(usage.total_cost_usd))
    .replace('{calls}', count(usage.calls))
    .replace('{time}', duration(usage.latency_ms))

  return (
    <div className="mt-4 border-t border-sand pt-3 text-[13px] text-steel">
      <div className="flex items-center justify-between gap-3">
        <p className="min-w-0 tabular-nums">
          {summary}
          {usage.has_unknown_cost && usage.total_cost_usd !== null && (
            <span className="block">{t('ai.someCostsUnknown')}</span>
          )}
        </p>
        <button
          type="button"
          aria-expanded={isOpen}
          aria-controls="run-details"
          onClick={() => setIsOpen(!isOpen)}
          className="press -my-1 flex min-h-8 flex-none items-center gap-1 rounded-full px-3 font-medium text-navy hover:bg-clay focus-visible:outline-2 focus-visible:outline-navy"
        >
          {t('ai.details')}
          <Icon
            name="chevronDown"
            size={14}
            className={`transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`}
          />
        </button>
      </div>
      {isOpen && (
        <ul id="run-details" className="slide-up mt-3 min-w-0 divide-y divide-sand">
          {usage.lines.map((line, position) => (
            <UsageRow key={`${line.step}-${line.model_label}-${position}`} line={line} />
          ))}
        </ul>
      )}
    </div>
  )
}
