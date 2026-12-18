import { useRef, useState, type ChangeEvent } from 'react'
import { t } from '../shared/i18n/t'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon } from '../shared/ui/Icon'
import { useUploadDocument } from './api'

const MAX_BYTES = 2 * 1024 * 1024
const ACCEPTED = ['.md', '.txt', '.pdf']

function problemWith(file: File): string | null {
  const name = file.name.toLowerCase()
  if (!ACCEPTED.some((suffix) => name.endsWith(suffix))) return t('documents.wrongType')
  if (file.size > MAX_BYTES) return t('documents.tooLarge')
  return null
}

export function DocumentUpload() {
  const input = useRef<HTMLInputElement>(null)
  const upload = useUploadDocument()
  const [problem, setProblem] = useState<string | null>(null)

  const choose = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    const fileProblem = problemWith(file)
    setProblem(fileProblem)
    if (!fileProblem) upload.mutate(file)
  }

  return (
    <div className="grid justify-items-end gap-2">
      <input
        ref={input}
        type="file"
        accept={ACCEPTED.join(',')}
        onChange={choose}
        className="sr-only"
        aria-label={t('documents.add')}
      />
      <Button
        size="sm"
        pending={upload.isPending}
        title={t('documents.accepted')}
        onClick={() => input.current?.click()}
      >
        <Icon name="upload" size={15} />
        {t('documents.add')}
      </Button>
      {problem && (
        <p role="alert" className="text-sm text-error">
          {problem}
        </p>
      )}
      {upload.error && <ErrorNotice error={upload.error} />}
    </div>
  )
}
