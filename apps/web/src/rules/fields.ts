import type { RuleValues } from '../shared/api/types'
import { t } from '../shared/i18n/t'

export type EditableRule =
  | 'max_refunds_per_12_months'
  | 'luis_approval_limit'
  | 'supervisor_approval_limit'
  | 'min_agent_confidence'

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
    key: 'supervisor_approval_limit',
    label: t('rules.supervisorLimit'),
    hint: t('rules.supervisorLimitHint'),
    prefix: '$',
    min: 0,
    max: 500,
    step: 0.01,
    format: (values) => `$${Number(values.supervisor_approval_limit).toFixed(2)}`,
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

// The form keeps the raw text of each field, so a cleared field stays blank.
export type RuleDraft = Record<EditableRule, string>

export function toDraft(values: RuleValues): RuleDraft {
  return {
    max_refunds_per_12_months: String(values.max_refunds_per_12_months),
    luis_approval_limit: String(values.luis_approval_limit),
    supervisor_approval_limit: String(values.supervisor_approval_limit),
    min_agent_confidence: String(values.min_agent_confidence),
  }
}

export function isValid(field: RuleField, raw: string): boolean {
  const value = Number(raw)
  return raw !== '' && Number.isFinite(value) && value >= field.min && value <= field.max
}

// Null while a field is blank, not a number or out of range. Number('') is 0, so a blank
// field must never become a saved 0.
export function parseDraft(values: RuleValues, draft: RuleDraft): RuleValues | null {
  if (!RULE_FIELDS.every((field) => isValid(field, draft[field.key].trim()))) return null
  return {
    ...values,
    max_refunds_per_12_months: Number(draft.max_refunds_per_12_months),
    luis_approval_limit: draft.luis_approval_limit.trim(),
    supervisor_approval_limit: draft.supervisor_approval_limit.trim(),
    min_agent_confidence: Number(draft.min_agent_confidence),
  }
}
