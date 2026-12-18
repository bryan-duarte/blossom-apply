import type { RuleValues } from '../shared/api/types'
import { t } from '../shared/i18n/t'

export type EditableRule =
  'max_refunds_per_12_months' | 'luis_approval_limit' | 'min_agent_confidence'

export type RuleField = {
  key: EditableRule
  label: string
  hint: string
  prefix?: string
  min: number
  max: number
  step: number
  format: (values: RuleValues) => string
}

const PERCENT = 100

export const RULE_FIELDS: RuleField[] = [
  {
    key: 'max_refunds_per_12_months',
    label: t('rules.maxRefunds'),
    hint: t('rules.maxRefundsHint'),
    min: 0,
    max: 12,
    step: 1,
    format: (values) => String(values.max_refunds_per_12_months),
  },
  {
    key: 'luis_approval_limit',
    label: t('rules.approvalLimit'),
    hint: t('rules.approvalLimitHint'),
    prefix: '$',
    min: 0,
    max: 1000,
    step: 0.01,
    format: (values) => `$${Number(values.luis_approval_limit).toFixed(2)}`,
  },
  {
    key: 'min_agent_confidence',
    label: t('rules.minConfidence'),
    hint: t('rules.minConfidenceHint'),
    min: 0.5,
    max: 1,
    step: 0.05,
    format: (values) => `${Math.round(values.min_agent_confidence * PERCENT)}%`,
  },
]

export function withField(values: RuleValues, key: EditableRule, raw: string): RuleValues {
  if (key === 'luis_approval_limit') return { ...values, luis_approval_limit: raw }
  return { ...values, [key]: Number(raw) }
}
