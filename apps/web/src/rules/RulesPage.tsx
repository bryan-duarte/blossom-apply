import { useQuery } from '@tanstack/react-query'
import { t } from '../shared/i18n/t'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { PageHeader } from '../shared/ui/PageHeader'
import { WorkRail } from '../console/WorkRail'
import { rulesQuery, useSaveRules } from './api'
import { RuleSetForm } from './RuleSetForm'

export function RulesPage() {
  const rules = useQuery(rulesQuery)
  const save = useSaveRules()
  return rules.data ? (
    <RuleSetForm
      key={rules.data.active.version}
      ruleSet={rules.data.active}
      history={rules.data.history}
      save={save}
    />
  ) : (
    <WorkRail railLabel={t('rules.impactTitle')} rail={null}>
      <PageHeader title={t('rules.title')} lead={t('rules.lead')} />
      {rules.isPending && <div aria-hidden className="h-96 animate-pulse rounded-3xl bg-clay/60" />}
      {rules.isError && <ErrorNotice error={rules.error} />}
    </WorkRail>
  )
}
