import type { RuleSet } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Icon } from '../shared/ui/Icon'
import { RULE_FIELDS } from './fields'

const AUTHOR_LABELS: Record<string, string> = { S02: t('actor.supervisor'), S14: t('actor.luis') }

const WHEN = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  year: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
})

type Change = { label: string; before: string; after: string }

function changes(current: RuleSet, previous: RuleSet): Change[] {
  return RULE_FIELDS.filter(
    (field) => field.format(current.values) !== field.format(previous.values),
  ).map((field) => ({
    label: field.label,
    before: field.format(previous.values),
    after: field.format(current.values),
  }))
}

export function RuleHistory({ history }: { history: RuleSet[] }) {
  const pairs = history.slice(0, -1).map((ruleSet, index) => ({
    ruleSet,
    lines: changes(ruleSet, history[index + 1]),
  }))
  if (pairs.length === 0) return <p className="text-sm text-steel">{t('rules.noHistory')}</p>
  return (
    <ol className="grid gap-4 text-sm">
      {pairs.map(({ ruleSet, lines }) => (
        <li key={ruleSet.version} className="grid grid-cols-[auto_minmax(0,1fr)] gap-3">
          <span className="rounded-lg bg-clay px-2 py-0.5 text-xs leading-5 font-semibold tabular-nums">
            v{ruleSet.version}
          </span>
          <div className="grid gap-1.5">
            <p className="text-[13px] text-steel">
              {t('rules.by')
                .replace('{name}', AUTHOR_LABELS[ruleSet.created_by] ?? ruleSet.created_by)
                .replace('{date}', WHEN.format(new Date(ruleSet.created_at)))}
            </p>
            {lines.length === 0 ? (
              <p>{t('rules.otherChanges')}</p>
            ) : (
              <ul className="grid gap-1">
                {lines.map((line) => (
                  <li key={line.label} className="flex flex-wrap items-center gap-x-2">
                    <span>{line.label}</span>
                    <span className="text-steel line-through tabular-nums">{line.before}</span>
                    <Icon name="chevronRight" size={13} className="text-steel" />
                    <span className="font-semibold tabular-nums">{line.after}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </li>
      ))}
    </ol>
  )
}
