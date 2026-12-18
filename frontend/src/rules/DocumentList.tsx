import { useQuery } from '@tanstack/react-query'
import type { PolicyDocumentView } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { documentsQuery } from './api'

const STATUS: Record<PolicyDocumentView['status'], { label: string; className: string }> = {
  processing: { label: t('documents.processing'), className: 'text-navy/60' },
  ready: { label: t('documents.ready'), className: 'text-success' },
  failed: { label: t('documents.failed'), className: 'text-error' },
}

export function DocumentList() {
  const documents = useQuery(documentsQuery)
  if (documents.isPending) {
    return <div aria-hidden className="h-24 animate-pulse rounded bg-navy/5" />
  }
  if (documents.isError) return <ErrorNotice error={documents.error} />
  if (documents.data.length === 0) {
    return <p className="text-sm text-navy/60">{t('documents.empty')}</p>
  }
  return (
    <ul className="divide-y divide-navy/10 text-sm" aria-live="polite">
      {documents.data.map((document) => (
        <li key={document.id} className="flex items-center justify-between gap-3 py-2">
          <span>{document.title}</span>
          <span className="flex items-center gap-4">
            <span className="text-xs text-navy/50 uppercase">{document.file_type}</span>
            <span className={`w-28 text-right ${STATUS[document.status].className}`}>
              {STATUS[document.status].label}
            </span>
          </span>
        </li>
      ))}
    </ul>
  )
}
