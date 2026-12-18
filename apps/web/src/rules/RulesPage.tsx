import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { t } from '../shared/i18n/t'
import { Badge } from '../shared/ui/Badge'
import { Card } from '../shared/ui/Card'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon } from '../shared/ui/Icon'
import { PageHeader } from '../shared/ui/PageHeader'
import { rulesQuery, useSaveRules } from './api'
import { DocumentList } from './DocumentList'
import { DocumentUpload } from './DocumentUpload'
import { RuleHistory } from './RuleHistory'
import { RuleSetForm } from './RuleSetForm'

export function RulesPage() {
  const rules = useQuery(rulesQuery)
  const save = useSaveRules()
  const [showHistory, setShowHistory] = useState(false)
  return (
    <div className="grid max-w-[1200px] gap-6 p-4 sm:p-6 lg:p-8">
      <PageHeader icon="sliders" title={t('rules.title')} lead={t('rules.lead')} />
      <div className="grid items-start gap-4 xl:grid-cols-2">
        <Card
          title={t('rules.refundRules')}
          icon="list"
          aside={
            rules.data && (
              <Badge tone="success" icon="check">
                {t('rules.activeVersion').replace('{version}', String(rules.data.active.version))}
              </Badge>
            )
          }
        >
          {rules.isPending && (
            <div aria-hidden className="h-32 animate-pulse rounded-2xl bg-clay" />
          )}
          {rules.isError && <ErrorNotice error={rules.error} />}
          {rules.data && (
            <div className="grid gap-4">
              <RuleSetForm
                key={rules.data.active.version}
                ruleSet={rules.data.active}
                save={save}
              />
              <div className="rounded-2xl bg-clay/60">
                <button
                  type="button"
                  aria-expanded={showHistory}
                  aria-controls="rule-history"
                  onClick={() => setShowHistory(!showHistory)}
                  className="press flex min-h-11 w-full items-center gap-2 rounded-2xl px-4 text-sm font-medium hover:bg-clay focus-visible:outline-2 focus-visible:outline-navy"
                >
                  <Icon name="history" size={16} />
                  {t('rules.history')}
                  <Icon
                    name="chevronDown"
                    size={15}
                    className={`ml-auto transition-transform duration-200 ${showHistory ? 'rotate-180' : ''}`}
                  />
                </button>
                {showHistory && (
                  <div id="rule-history" className="slide-up px-4 pt-1 pb-4">
                    <RuleHistory history={rules.data.history} />
                  </div>
                )}
              </div>
            </div>
          )}
        </Card>
        <Card
          title={t('documents.title')}
          icon="book"
          description={t('documents.lead')}
          aside={<DocumentUpload />}
        >
          <DocumentList />
        </Card>
      </div>
    </div>
  )
}
