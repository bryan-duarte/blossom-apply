import { useQuery } from '@tanstack/react-query'
import { t } from '../shared/i18n/t'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { PageHeader } from '../shared/ui/PageHeader'
import { rulesQuery, useSaveRules } from './api'
import { RuleSetForm } from './RuleSetForm'

export function RulesPage() {
  const rules = useQuery(rulesQuery)
  const save = useSaveRules()
  return (
    <div className="grid max-w-[1200px] gap-6 p-4 sm:p-6 lg:p-8">
      <PageHeader icon="sliders" title={t('rules.title')} lead={t('rules.lead')} />
      {rules.isPending && (
        <div aria-hidden className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_360px]">
          <div className="h-96 animate-pulse rounded-3xl bg-white/70" />
          <div className="h-64 animate-pulse rounded-3xl bg-white/70" />
        </div>
      )}
      {rules.isError && <ErrorNotice error={rules.error} />}
      {rules.data && (
        <RuleSetForm
          key={rules.data.active.version}
          ruleSet={rules.data.active}
          history={rules.data.history}
          save={save}
        />
      )}
    </div>
  )
}
