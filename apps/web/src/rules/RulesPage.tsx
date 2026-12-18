import { useQuery } from '@tanstack/react-query'
import { t } from '../shared/i18n/t'
import { Card } from '../shared/ui/Card'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { rulesQuery, useSaveRules } from './api'
import { DocumentList } from './DocumentList'
import { DocumentUpload } from './DocumentUpload'
import { RuleHistory } from './RuleHistory'
import { RuleSetForm } from './RuleSetForm'

export function RulesPage() {
  const rules = useQuery(rulesQuery)
  const save = useSaveRules()
  return (
    <div className="grid gap-5 p-4 sm:p-6 lg:p-8">
      <header className="grid gap-2">
        <p className="text-sm font-semibold text-terracotta">{t('console.admin')}</p>
        <h1 className="text-[32px] leading-tight font-semibold tracking-[-0.04em] sm:text-[40px]">
          {t('rules.title')}
        </h1>
        <p className="max-w-[68ch] text-steel">{t('rules.lead')}</p>
      </header>
      <div className="grid gap-4 xl:grid-cols-2">
        <Card
          title={t('rules.refundRules')}
          aside={
            rules.data && (
              <span className="text-sm text-steel">
                {t('rules.activeVersion').replace('{version}', String(rules.data.active.version))}
              </span>
            )
          }
        >
          {rules.isPending && (
            <div aria-hidden className="h-32 animate-pulse rounded-2xl bg-clay" />
          )}
          {rules.isError && <ErrorNotice error={rules.error} />}
          {rules.data && (
            <div className="space-y-4">
              <RuleSetForm
                key={rules.data.active.version}
                ruleSet={rules.data.active}
                save={save}
              />
              <details className="text-sm">
                <summary className="min-h-8 cursor-pointer">{t('rules.history')}</summary>
                <div className="pt-3">
                  <RuleHistory history={rules.data.history} />
                </div>
              </details>
            </div>
          )}
        </Card>
        <Card title={t('documents.title')} aside={<DocumentUpload />}>
          <DocumentList />
        </Card>
      </div>
    </div>
  )
}
