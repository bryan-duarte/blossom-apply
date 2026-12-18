import { useState, type FormEvent } from 'react'
import { useActor } from '../shared/actor/context'
import type { RuleSet } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import type { useSaveRules } from './api'
import { RULE_FIELDS, withField } from './fields'

type Props = { ruleSet: RuleSet; save: ReturnType<typeof useSaveRules> }

export function RuleSetForm({ ruleSet, save }: Props) {
  const { actor } = useActor()
  const [values, setValues] = useState(ruleSet.values)
  const editable = actor.role === 'supervisor'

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
            className="w-28 rounded-md border border-navy/20 px-2 py-1 text-right tabular-nums focus-visible:outline-2 focus-visible:outline-navy disabled:bg-clay/40"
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
