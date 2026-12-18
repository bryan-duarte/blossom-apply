import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import type { PolicyDocumentView } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { isAdmin, meQuery, staffQuery } from '../shared/staff/api'
import { Badge, type BadgeTone } from '../shared/ui/Badge'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { Illustration } from '../shared/ui/Illustration'
import { PageHeader } from '../shared/ui/PageHeader'
import { WorkRail } from '../console/WorkRail'
import { documentsQuery, useApproveDocument } from './api'
import { DocumentDrop, DocumentUpload } from './DocumentUpload'

const STATUS: Record<
  PolicyDocumentView['status'],
  { label: string; tone: BadgeTone; icon?: IconName; note: string }
> = {
  processing: {
    label: t('documents.processing'),
    tone: 'working',
    note: t('documents.processingNote'),
  },
  pending_review: {
    label: t('documents.pendingReview'),
    tone: 'accent',
    icon: 'info',
    note: t('documents.pendingReviewNote'),
  },
  ready: {
    label: t('documents.ready'),
    tone: 'success',
    icon: 'check',
    note: t('documents.readyNote'),
  },
  ready_partial: {
    label: t('documents.ready'),
    tone: 'success',
    icon: 'check',
    note: t('documents.readyPartialNote'),
  },
  failed: {
    label: t('documents.failed'),
    tone: 'error',
    icon: 'alert',
    note: t('documents.failedNote'),
  },
}

const ADDED = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  year: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
})

export function DocumentsPage() {
  const documents = useQuery(documentsQuery)
  const canUpload = isAdmin(useQuery(meQuery).data)
  const [chosenId, setChosenId] = useState<string | null>(null)
  const list = documents.data ?? []
  const selected = list.find((document) => document.id === chosenId) ?? list[0]
  const ready = list.filter(
    (document) => document.status === 'ready' || document.status === 'ready_partial',
  ).length

  return (
    <WorkRail
      railLabel={t('documents.library')}
      rail={selected ? <DocumentDetail key={selected.id} document={selected} /> : null}
    >
      <PageHeader
        title={t('nav.documents')}
        lead={t('documents.lead')}
        actions={canUpload ? <DocumentUpload /> : undefined}
      />
      {documents.isPending && (
        <div aria-hidden className="grid gap-3">
          {[0, 1, 2].map((row) => (
            <div key={row} className="h-12 animate-pulse rounded-2xl bg-clay" />
          ))}
        </div>
      )}
      {documents.isError && <ErrorNotice error={documents.error} />}
      {documents.data && list.length === 0 && (
        <div className="grid justify-items-center gap-4 px-6 py-10 text-center">
          <Illustration name="policy-search" size="lg" />
          <p className="max-w-sm text-sm text-steel">{t('documents.empty')}</p>
          {canUpload && (
            <div className="w-full max-w-md">
              <DocumentDrop />
            </div>
          )}
        </div>
      )}
      {selected && (
        <div className="grid gap-6">
          <section aria-labelledby="library-title" className="grid gap-3">
            <div className="flex items-center justify-between gap-3">
              <h2 id="library-title" className="text-[15px] font-semibold">
                {t('documents.library')}
              </h2>
              <span className="text-[13px] text-steel tabular-nums">
                {t('documents.readyCount')
                  .replace('{ready}', String(ready))
                  .replace('{total}', String(list.length))}
              </span>
            </div>
            <ul className="divide-y divide-sand border-y border-sand" aria-live="polite">
              {list.map((document) => {
                const status = STATUS[document.status]
                const isSelected = document.id === selected.id
                return (
                  <li key={document.id}>
                    <button
                      type="button"
                      aria-pressed={isSelected}
                      onClick={() => setChosenId(document.id)}
                      className={`flex min-h-14 w-full items-center gap-3 px-3 text-left focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-navy ${
                        isSelected ? 'bg-clay' : 'hover:bg-clay/50'
                      }`}
                    >
                      <Icon name="file" size={17} className="flex-none text-steel" />
                      <span className="grid min-w-0 flex-1">
                        <span className="truncate font-medium">{document.title}</span>
                        <span className="text-[13px] text-steel">
                          {t('documents.meta')
                            .replace('{type}', document.file_type.toUpperCase())
                            .replace('{count}', String(document.chunk_count))}
                        </span>
                      </span>
                      <Badge tone={status.tone} icon={status.icon}>
                        {status.label}
                      </Badge>
                    </button>
                  </li>
                )
              })}
            </ul>
          </section>
          {canUpload && <DocumentDrop />}
        </div>
      )}
    </WorkRail>
  )
}

function DocumentDetail({ document }: { document: PolicyDocumentView }) {
  const staff = useQuery(staffQuery)
  const me = useQuery(meQuery).data
  const approve = useApproveDocument()
  // A different admin approves: the person who added the document cannot.
  const mayApprove =
    document.status === 'pending_review' && isAdmin(me) && me?.id !== document.created_by
  const status = STATUS[document.status]
  const author =
    staff.data?.find((member) => member.id === document.created_by)?.name ?? document.created_by
  return (
    <section aria-labelledby="document-title" className="fade-in grid gap-5">
      <div className="flex items-start justify-between gap-4">
        <div className="grid min-w-0 gap-2">
          <h2
            id="document-title"
            className="text-[22px] leading-tight font-semibold tracking-[-0.02em] break-words"
          >
            {document.title}
          </h2>
          <Badge tone={status.tone} icon={status.icon}>
            {status.label}
          </Badge>
        </div>
      </div>
      <p
        className={`flex items-start gap-2 rounded-2xl px-4 py-3 text-sm ${
          document.status === 'failed' ? 'bg-error/10 text-error' : 'bg-clay/70'
        }`}
        role={document.status === 'failed' ? 'alert' : undefined}
      >
        <Icon
          name={document.status === 'failed' ? 'alert' : 'info'}
          size={16}
          className="mt-0.5 flex-none"
        />
        {document.status === 'failed' && document.error ? document.error : status.note}
      </p>
      {mayApprove && (
        <div className="flex flex-wrap items-center gap-3">
          <Button
            variant="primary"
            pending={approve.isPending}
            onClick={() => approve.mutate(document.id)}
          >
            <Icon name="check" size={16} strokeWidth={2.2} />
            {t('documents.approve')}
          </Button>
          {approve.error && <ErrorNotice error={approve.error} />}
        </div>
      )}
      <dl className="divide-y divide-sand border-y border-sand text-sm">
        {[
          { label: t('documents.type'), value: document.file_type.toUpperCase() },
          { label: t('documents.sections'), value: String(document.chunk_count) },
          { label: t('documents.addedBy'), value: author },
          { label: t('documents.addedOn'), value: ADDED.format(new Date(document.created_at)) },
        ].map((fact) => (
          <div key={fact.label} className="flex items-baseline justify-between gap-3 py-2.5">
            <dt className="text-steel">{fact.label}</dt>
            <dd className="font-semibold tabular-nums">{fact.value}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}
