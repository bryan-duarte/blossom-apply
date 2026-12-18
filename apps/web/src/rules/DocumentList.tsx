import { useQuery } from '@tanstack/react-query'
import type { PolicyDocumentView } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Badge, type BadgeTone } from '../shared/ui/Badge'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { documentsQuery } from './api'

const STATUS: Record<
  PolicyDocumentView['status'],
  { label: string; tone: BadgeTone; icon?: IconName }
> = {
  processing: { label: t('documents.processing'), tone: 'working' },
  ready: { label: t('documents.ready'), tone: 'success', icon: 'check' },
  failed: { label: t('documents.failed'), tone: 'error', icon: 'alert' },
}

export function DocumentList() {
  const documents = useQuery(documentsQuery)
  if (documents.isPending) {
    return <div aria-hidden className="h-40 animate-pulse rounded-2xl bg-clay" />
  }
  if (documents.isError) return <ErrorNotice error={documents.error} />
  if (documents.data.length === 0) {
    return (
      <div className="grid justify-items-center gap-2 rounded-2xl border border-dashed border-fog px-6 py-10 text-center">
        <Icon name="file" size={22} className="text-steel" />
        <p className="text-sm text-steel">{t('documents.empty')}</p>
      </div>
    )
  }
  return (
    <ul className="divide-y divide-sand" aria-live="polite">
      {documents.data.map((document) => {
        const status = STATUS[document.status]
        return (
          <li key={document.id} className="flex items-center gap-3 py-3 first:pt-0 last:pb-0">
            <span className="grid size-9 flex-none place-items-center rounded-xl bg-clay">
              <Icon name="file" size={17} />
            </span>
            <span className="grid min-w-0 flex-1">
              <span className="truncate font-medium">{document.title}</span>
              <span className="text-[13px] text-steel">
                {document.status === 'failed' && document.error
                  ? document.error
                  : t('documents.meta')
                      .replace('{type}', document.file_type.toUpperCase())
                      .replace('{count}', String(document.chunk_count))}
              </span>
            </span>
            <Badge tone={status.tone} icon={status.icon}>
              {status.label}
            </Badge>
          </li>
        )
      })}
    </ul>
  )
}
