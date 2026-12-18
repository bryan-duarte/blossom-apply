import type { CaseDetail, ScreeningView } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Card } from '../shared/ui/Card'
import { Icon } from '../shared/ui/Icon'
import { money } from './labels'

const PERCENT = 100

const TOPIC_LABELS: Record<NonNullable<ScreeningView['topic']>, string> = {
  fee_refund: t('topic.fee_refund'),
  card_issue: t('topic.card_issue'),
  address_change: t('topic.address_change'),
  statement_question: t('topic.statement_question'),
  other: t('topic.other'),
}

const RISK_LABELS: Record<ScreeningView['risk_level'], string> = {
  low: t('risk.low'),
  review: t('risk.review'),
  high: t('risk.high'),
}

const PERSONAL_DATA_LABELS: Record<string, string> = {
  CREDIT_DEBIT_CARD_NUMBER: 'card number',
  CREDIT_DEBIT_CARD_CVV: 'card code',
  US_SOCIAL_SECURITY_NUMBER: 'SSN',
  US_BANK_ACCOUNT_NUMBER: 'account number',
  EMAIL: 'email',
  PHONE: 'phone number',
  NAME: 'name',
  ADDRESS: 'address',
  PIN: 'PIN',
  PASSWORD: 'password',
}

const LANGUAGES = new Intl.DisplayNames(['en'], { type: 'language' })

const dataName = (type: string) =>
  PERSONAL_DATA_LABELS[type] ?? type.toLowerCase().replaceAll('_', ' ')

function personalData(types: string[]): string {
  if (types.length === 0) return t('screen.piiNone')
  return t('screen.piiHid').replace('{items}', types.map(dataName).join(', '))
}

// The guardrail writes hidden data as {TYPE}. Show a plain label in its place.
const HIDDEN_DATA = /\{([A-Z_]+)\}/g

function MaskedText({ text }: { text: string }) {
  return text.split(HIDDEN_DATA).map((part, index) =>
    index % 2 === 1 ? (
      <span key={index} className="rounded-md bg-navy px-1.5 text-[0.92em] text-white">
        {t('screen.hiddenData').replace('{item}', dataName(part))}
      </span>
    ) : (
      part
    ),
  )
}

function language(code: string | null): string {
  if (!code) return t('screen.unknown')
  try {
    return LANGUAGES.of(code) ?? code
  } catch {
    return code
  }
}

export function MessageCard({ detail }: { detail: CaseDetail }) {
  const screening = detail.screening
  const fields: { label: string; value: string; tone?: 'error' | 'success' }[] = [
    {
      label: t('screen.topic'),
      value: screening.topic ? TOPIC_LABELS[screening.topic] : t('topic.none'),
    },
    {
      label: t('screen.match'),
      value: t('case.sure').replace(
        '{percent}',
        String(Math.round(screening.topic_probability * PERCENT)),
      ),
    },
    {
      label: t('screen.risk'),
      value: RISK_LABELS[screening.risk_level],
      tone: screening.risk_level === 'high' ? 'error' : undefined,
    },
    {
      label: t('screen.injection'),
      value: screening.injection_detected ? t('screen.found') : t('screen.none'),
      tone: screening.injection_detected ? 'error' : 'success',
    },
    { label: t('screen.pii'), value: personalData(screening.personal_data_masked) },
    { label: t('screen.language'), value: language(detail.language) },
    {
      label: t('screen.amount'),
      value: detail.amount_in_question ? money(detail.amount_in_question) : t('screen.unknown'),
    },
  ]

  return (
    <Card title={t('case.asked')} icon="user" description={t('case.checksNote')}>
      {screening.injection_detected && (
        <p className="mb-3 flex items-start gap-2 rounded-xl bg-error/10 px-4 py-3 text-sm text-error">
          <Icon name="alert" className="mt-0.5" />
          {t('case.injectionWarning')}
        </p>
      )}
      <blockquote className="rounded-2xl bg-clay px-4 py-3.5 text-[17px] leading-relaxed break-words whitespace-pre-wrap">
        {detail.masked_message ? (
          <MaskedText text={detail.masked_message} />
        ) : (
          t('case.messageHidden')
        )}
      </blockquote>
      <h3 className="mt-5 mb-2 flex items-center gap-1.5 text-sm font-semibold">
        <Icon name="shieldCheck" size={16} />
        {t('case.checks')}
      </h3>
      <dl className="grid grid-cols-[repeat(auto-fill,minmax(150px,1fr))] overflow-hidden rounded-2xl border border-sand">
        {fields.map((field) => (
          <div key={field.label} className="-mr-px -mb-px border-r border-b border-sand px-4 py-3">
            <dt className="text-[13px] text-steel">{field.label}</dt>
            <dd
              className={`mt-0.5 font-semibold ${
                field.tone === 'error'
                  ? 'text-error'
                  : field.tone === 'success'
                    ? 'text-success'
                    : ''
              }`}
            >
              {field.value}
            </dd>
          </div>
        ))}
      </dl>
      {screening.reasons.length > 0 && (
        <ul className="mt-3 grid gap-1.5 text-sm">
          {screening.reasons.map((reason) => (
            <li key={reason.code} className="flex items-start gap-2">
              <Icon name="info" size={16} className="mt-0.5 text-steel" />
              {reason.message}
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}
