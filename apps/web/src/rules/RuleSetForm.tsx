import { useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import type { RuleSet } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { isAdmin, meQuery } from '../shared/staff/api'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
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
    <form onSubmit={submit} className="space-y-3">
      {RULE_FIELDS.map((field) => (
        <label key={field.key} className="flex items-center justify-between gap-4 text-sm">
          <span>{field.label}</span>
          <input
            type="number"
            disabled={!editable}
            min={field.min}
            max={field.max}
            step={field.step}
            value={String(values[field.key])}
            onChange={(event) => setValues(withField(values, field.key, event.target.value))}
            className="min-h-10 w-28 rounded-xl border border-fog bg-white px-3 text-right text-base tabular-nums focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy disabled:border-sand disabled:bg-clay/50"
          />
        </label>
      ))}
      {save.error && <ErrorNotice error={save.error} />}
      {save.data && (
        <p role="status" className="text-sm text-success">
          {t('rules.saved').replace('{version}', String(save.data.version))}
        </p>
      )}
      {editable ? (
        <div className="flex justify-end">
          <Button variant="primary" type="submit" pending={save.isPending}>
            {t('rules.saveVersion')}
          </Button>
        </div>
      ) : (
        <p className="text-sm text-navy/60">{t('rules.supervisorOnly')}</p>
      )}
    </form>
  )
}
