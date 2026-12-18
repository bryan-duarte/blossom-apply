import { useQuery } from '@tanstack/react-query'
import { t } from '../shared/i18n/t'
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
    <section className="space-y-6">
      <h1 className="text-2xl font-semibold">{t('rules.title')}</h1>
      <div className="grid gap-6 md:grid-cols-2">
        <div className="space-y-4 rounded-lg border border-navy/10 bg-white p-6">
          <div className="flex items-baseline justify-between">
            <h2 className="text-xs font-semibold tracking-wide text-navy/50 uppercase">
              {t('rules.refundRules')}
            </h2>
            {rules.data && (
              <span className="text-xs text-navy/60">
                {t('rules.activeVersion').replace('{version}', String(rules.data.active.version))}
              </span>
            )}
          </div>
          {rules.isPending && <div aria-hidden className="h-32 animate-pulse rounded bg-navy/5" />}
          {rules.isError && <ErrorNotice error={rules.error} />}
          {rules.data && (
            <>
              <RuleSetForm
                key={rules.data.active.version}
                ruleSet={rules.data.active}
                save={save}
              />
              <details className="text-sm">
                <summary className="cursor-pointer text-navy/70">{t('rules.history')}</summary>
                <div className="pt-3">
                  <RuleHistory history={rules.data.history} />
                </div>
              </details>
            </>
          )}
        </div>
        <div className="space-y-4 rounded-lg border border-navy/10 bg-white p-6">
          <div className="flex items-start justify-between gap-3">
            <h2 className="text-xs font-semibold tracking-wide text-navy/50 uppercase">
              {t('documents.title')}
            </h2>
            <DocumentUpload />
          </div>
          <DocumentList />
        </div>
      </div>
    </section>
  )
}
