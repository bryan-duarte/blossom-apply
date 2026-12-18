import { useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { queueQuery } from '../case-review/api'
import { GROUP_OF_STATUS } from '../case-review/labels'
import type { CaseSummary, RuleSet, RuleValues } from '../shared/api/types'
import { money } from '../shared/format'
import { t } from '../shared/i18n/t'
import { isAdmin, meQuery } from '../shared/staff/api'
import { Badge } from '../shared/ui/Badge'
import { Button } from '../shared/ui/Button'
import { PageHeader } from '../shared/ui/PageHeader'
import { Section } from '../shared/ui/Section'
import { WorkRail } from '../console/WorkRail'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon } from '../shared/ui/Icon'
import { Illustration } from '../shared/ui/Illustration'
import type { useSaveRules } from './api'
import { isValid, parseDraft, RULE_FIELDS, toDraft } from './fields'
import { RuleHistory } from './RuleHistory'

type Props = { ruleSet: RuleSet; history: RuleSet[]; save: ReturnType<typeof useSaveRules> }

// The amounts of open requests: cases that still wait for a person or for the assistant.
function openAmounts(cases: CaseSummary[]): number[] {
  return cases
    .filter((item) => {
      const group = GROUP_OF_STATUS[item.status]
      return group !== null && group !== 'done'
    })
    .map((item) => Number(item.amount_in_question ?? 0))
    .filter((amount) => amount > 0)
}

export function RuleSetForm({ ruleSet, history, save }: Props) {
  const me = useQuery(meQuery)
  const queue = useQuery(queueQuery)
  const [draft, setDraft] = useState(() => toDraft(ruleSet.values))
  const parsed = parseDraft(ruleSet.values, draft)
  const values = parsed ?? ruleSet.values
  const unchanged = RULE_FIELDS.every(
    (field) => draft[field.key] === String(ruleSet.values[field.key]),
  )
  const editable = isAdmin(me.data)
  const amounts = openAmounts(queue.data?.items ?? [])

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (parsed === null) return
    save.mutate({ values: parsed, basedOnVersion: ruleSet.version })
  }

  return (
    <WorkRail
      railLabel={t('rules.impactTitle')}
      rail={
        <>
          <Impact
            active={ruleSet.values}
            draft={values}
            amounts={amounts}
            queueReady={!!queue.data}
          />
          <Section title={t('rules.history')}>
            <RuleHistory history={history} />
          </Section>
        </>
      }
    >
      <PageHeader
        title={t('rules.title')}
        lead={t('rules.lead')}
        badge={
          <Badge tone="success" icon="check">
            {t('rules.activeVersion').replace('{version}', String(ruleSet.version))}
          </Badge>
        }
      />
      <form onSubmit={submit} aria-label={t('rules.refundRules')} className="grid gap-4">
        <div className="divide-y divide-sand border-y border-sand">
          {RULE_FIELDS.map((field) => {
            const id = `rule-${field.key}`
            return (
              <div key={field.key} className="grid gap-4 py-5">
                <div className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-6 gap-y-1">
                  <label htmlFor={id} className="grid gap-0.5">
                    <span className="font-semibold">{field.label}</span>
                    <span className="text-[13px] text-steel">{field.hint}</span>
                  </label>
                  <span className="relative">
                    {field.prefix && (
                      <span
                        aria-hidden
                        className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-steel"
                      >
                        {field.prefix}
                      </span>
                    )}
                    <input
                      id={id}
                      type="number"
                      disabled={!editable}
                      min={field.min}
                      max={field.max}
                      step={field.step}
                      value={draft[field.key]}
                      aria-invalid={!isValid(field, draft[field.key].trim())}
                      onChange={(event) => setDraft({ ...draft, [field.key]: event.target.value })}
                      className={`min-h-11 w-32 rounded-xl border border-fog bg-white pr-3 text-right text-base font-medium tabular-nums hover:border-steel focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy aria-invalid:border-error disabled:border-sand disabled:bg-clay/50 ${
                        field.prefix ? 'pl-7' : 'pl-3'
                      }`}
                    />
                  </span>
                </div>
                {field.key === 'luis_approval_limit' && amounts.length > 0 && (
                  <LimitScale limit={Number(values.luis_approval_limit)} amounts={amounts} />
                )}
              </div>
            )
          })}
        </div>
        {save.error && <ErrorNotice error={save.error} />}
        {save.data && (
          <p
            role="status"
            className="flex items-center gap-2 rounded-xl bg-success/10 px-4 py-3 text-sm font-medium text-success"
          >
            <Icon name="check" size={16} strokeWidth={2.2} />
            {t('rules.saved').replace('{version}', String(save.data.version))}
          </p>
        )}
        {editable ? (
          <div className="flex flex-wrap items-center justify-between gap-4">
            <p className="max-w-md text-[13px] text-steel">
              {t('rules.nextVersion').replace('{version}', String(ruleSet.version + 1))}
            </p>
            <span className="flex gap-2">
              <Button disabled={unchanged} onClick={() => setDraft(toDraft(ruleSet.values))}>
                {t('rules.discard')}
              </Button>
              <Button
                variant="primary"
                type="submit"
                disabled={parsed === null}
                pending={save.isPending}
              >
                <Icon name="check" size={16} strokeWidth={2.2} />
                {t('rules.saveVersion')}
              </Button>
            </span>
          </div>
        ) : (
          <p className="flex items-center gap-2 text-sm text-steel">
            <Icon name="lock" size={15} />
            {t('rules.supervisorOnly')}
          </p>
        )}
      </form>
    </WorkRail>
  )
}

function LimitScale({ limit, amounts }: { limit: number; amounts: number[] }) {
  const STEP = 50
  const top = Math.ceil(Math.max(limit * 1.5, ...amounts, STEP) / STEP) * STEP
  const at = (amount: number) => `${Math.min(100, (amount / top) * 100)}%`
  return (
    <figure className="grid gap-2">
      <div aria-hidden className="relative h-6">
        <span
          className="absolute top-2 left-0 h-2 rounded-l-full bg-navy"
          style={{ width: at(limit) }}
        />
        <span
          className="absolute top-2 right-0 h-2 rounded-r-full bg-terracotta"
          style={{ left: at(limit) }}
        />
        {amounts.map((amount, index) => (
          <span
            key={`${amount}-${index}`}
            className={`absolute top-1 size-4 -translate-x-1/2 rounded-full border-2 border-white ${
              amount > limit ? 'bg-terracotta-deep' : 'bg-navy'
            }`}
            style={{ left: at(amount) }}
          />
        ))}
        <span
          className="absolute -top-0.5 h-7 w-1 -translate-x-1/2 rounded-full bg-navy"
          style={{ left: at(limit) }}
        />
      </div>
      <figcaption className="flex flex-wrap justify-between gap-x-4 gap-y-1 text-[13px] text-steel">
        <span className="flex items-center gap-1.5">
          <span aria-hidden className="size-2.5 rounded-full bg-navy" />
          {t('rules.scaleReviewer').replace('{amount}', money(String(limit)))}
        </span>
        <span className="flex items-center gap-1.5">
          <span aria-hidden className="size-2.5 rounded-full bg-terracotta" />
          {t('rules.scaleAdmin')}
        </span>
        <span className="tabular-nums">
          {t('rules.scaleDots').replace('{count}', String(amounts.length))}
        </span>
      </figcaption>
    </figure>
  )
}

type ImpactProps = { active: RuleValues; draft: RuleValues; amounts: number[]; queueReady: boolean }

function Impact({ active, draft, amounts, queueReady }: ImpactProps) {
  const changed = RULE_FIELDS.filter((field) => field.format(active) !== field.format(draft))
  const overNow = amounts.filter((amount) => amount > Number(active.luis_approval_limit)).length
  const overNext = amounts.filter((amount) => amount > Number(draft.luis_approval_limit)).length
  const limitChanged = changed.some((field) => field.key === 'luis_approval_limit')
  return (
    <Section title={t('rules.impactTitle')}>
      {changed.length === 0 ? (
        <div className="grid justify-items-center gap-3 pb-2 text-center">
          <Illustration name="rules-balance" size="md" />
          <p className="max-w-64 text-sm text-steel">{t('rules.impactEmpty')}</p>
        </div>
      ) : (
        <div className="grid gap-4">
          {limitChanged && queueReady && (
            <div className="grid gap-1">
              <p className="text-[13px] text-steel">{t('rules.impactOver')}</p>
              <p className="flex items-center gap-2 text-[32px] leading-none font-bold tracking-[-0.04em] tabular-nums">
                <span className="text-steel">{overNow}</span>
                <Icon name="chevronRight" size={20} className="text-steel" />
                {overNext}
              </p>
              <p className="text-[13px] text-steel">{t('rules.impactOverNote')}</p>
            </div>
          )}
          <ul className="grid gap-2 border-t border-sand pt-4 text-sm">
            {changed.map((field) => (
              <li key={field.key} className="grid gap-0.5">
                <span className="text-steel">{field.label}</span>
                <span className="flex items-center gap-2 font-semibold tabular-nums">
                  <span className="font-normal text-steel line-through">
                    {field.format(active)}
                  </span>
                  <Icon name="chevronRight" size={13} className="text-steel" />
                  {field.format(draft)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Section>
  )
}
