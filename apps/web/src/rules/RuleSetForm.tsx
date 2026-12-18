import { useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import type { RuleSet } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { isAdmin, meQuery } from '../shared/staff/api'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon } from '../shared/ui/Icon'
import type { useSaveRules } from './api'
import { RULE_FIELDS, withField } from './fields'

type Props = { ruleSet: RuleSet; save: ReturnType<typeof useSaveRules> }

export function RuleSetForm({ ruleSet, save }: Props) {
  const me = useQuery(meQuery)
  const [values, setValues] = useState(ruleSet.values)
  const editable = isAdmin(me.data)

  const submit = (event: FormEvent) => {
    event.preventDefault()
    save.mutate({ values, basedOnVersion: ruleSet.version })
  }

  return (
    <form onSubmit={submit} className="grid">
      <div className="divide-y divide-sand">
        {RULE_FIELDS.map((field) => {
          const id = `rule-${field.key}`
          return (
            <div
              key={field.key}
              className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-6 py-4 first:pt-0"
            >
              <label htmlFor={id} className="grid gap-0.5">
                <span className="font-medium">{field.label}</span>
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
                  value={String(values[field.key])}
                  onChange={(event) => setValues(withField(values, field.key, event.target.value))}
                  className={`min-h-11 w-32 rounded-xl border border-fog bg-white pr-3 text-right text-base font-medium tabular-nums hover:border-steel focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy disabled:border-sand disabled:bg-clay/50 ${
                    field.prefix ? 'pl-7' : 'pl-3'
                  }`}
                />
              </span>
            </div>
          )
        })}
      </div>
      {save.error && <ErrorNotice error={save.error} />}
      {save.data && (
        <p
          role="status"
          className="mt-2 flex items-center gap-2 rounded-xl bg-success/10 px-4 py-3 text-sm font-medium text-success"
        >
          <Icon name="check" size={16} strokeWidth={2.2} />
          {t('rules.saved').replace('{version}', String(save.data.version))}
        </p>
      )}
      {editable ? (
        <div className="mt-2 flex items-center justify-between gap-4 border-t border-sand pt-4">
          <p className="text-[13px] text-steel">
            {t('rules.nextVersion').replace('{version}', String(ruleSet.version + 1))}
          </p>
          <Button variant="primary" type="submit" pending={save.isPending}>
            <Icon name="check" size={16} strokeWidth={2.2} />
            {t('rules.saveVersion')}
          </Button>
        </div>
      ) : (
        <p className="mt-2 flex items-center gap-2 border-t border-sand pt-4 text-sm text-steel">
          <Icon name="lock" size={15} />
          {t('rules.supervisorOnly')}
        </p>
      )}
    </form>
  )
}
