import type { RuleSet } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { RULE_FIELDS } from './fields'

const AUTHOR_LABELS: Record<string, string> = { S02: t('actor.supervisor'), S14: t('actor.luis') }

function changes(current: RuleSet, previous: RuleSet): string[] {
  return RULE_FIELDS.filter(
    (field) => field.format(current.values) !== field.format(previous.values),
  ).map(
    (field) => `${field.label}: ${field.format(previous.values)} → ${field.format(current.values)}`,
  )
}

export function RuleHistory({ history }: { history: RuleSet[] }) {
  const pairs = history.slice(0, -1).map((ruleSet, index) => ({
    ruleSet,
    lines: changes(ruleSet, history[index + 1]),
  }))
  if (pairs.length === 0) return <p className="text-sm text-navy/60">{t('rules.noHistory')}</p>
  return (
    <ul className="space-y-2 text-sm">
      {pairs.map(({ ruleSet, lines }) => (
        <li key={ruleSet.version}>
          <span className="font-medium">
            {t('rules.version').replace('{version}', String(ruleSet.version))}
          </span>
          <span className="text-navy/60">
            {' · '}
            {AUTHOR_LABELS[ruleSet.created_by] ?? ruleSet.created_by} ·{' '}
            {new Date(ruleSet.created_at).toLocaleString()}
          </span>
          <ul className="ml-4 text-navy/80">
            {(lines.length ? lines : [t('rules.otherChanges')]).map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </li>
      ))}
    </ul>
  )
}
