import { useRef, useState, type ChangeEvent, type DragEvent } from 'react'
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

function useFileUpload() {
  const upload = useUploadDocument()
  const [problem, setProblem] = useState<string | null>(null)
  const send = (file: File | undefined) => {
    if (!file) return
    const fileProblem = problemWith(file)
    setProblem(fileProblem)
    if (!fileProblem) upload.mutate(file)
  }
  return { upload, problem, send }
}

export function DocumentUpload() {
  const input = useRef<HTMLInputElement>(null)
  const { upload, problem, send } = useFileUpload()

  const choose = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    send(file)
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
        variant="primary"
        pending={upload.isPending}
        title={t('documents.accepted')}
        onClick={() => input.current?.click()}
      >
        <Icon name="upload" size={16} />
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

// A drop area for one file. Keyboard users open the file picker with the same control.
export function DocumentDrop() {
  const { upload, problem, send } = useFileUpload()
  const [over, setOver] = useState(false)

  const drop = (event: DragEvent<HTMLLabelElement>) => {
    event.preventDefault()
    setOver(false)
    send(event.dataTransfer.files[0])
  }

  return (
    <div className="grid gap-2">
      <label
        onDragOver={(event) => {
          event.preventDefault()
          setOver(true)
        }}
        onDragLeave={() => setOver(false)}
        onDrop={drop}
        className={`grid cursor-pointer justify-items-center gap-1.5 rounded-3xl border-[1.5px] border-dashed px-6 py-6 text-center transition-colors focus-within:outline-2 focus-within:outline-navy ${
          over ? 'border-navy bg-white' : 'border-fog bg-white/50 hover:border-steel'
        }`}
      >
        <input
          type="file"
          accept={ACCEPTED.join(',')}
          onChange={(event) => {
            send(event.target.files?.[0])
            event.target.value = ''
          }}
          className="sr-only"
        />
        <Icon name="upload" size={21} className="text-steel" />
        <span className="text-sm font-medium">
          {upload.isPending ? t('documents.uploading') : t('documents.drop')}
        </span>
        <span className="text-[13px] text-steel">{t('documents.accepted')}</span>
      </label>
      {problem && (
        <p role="alert" className="text-sm text-error">
          {problem}
        </p>
      )}
      {upload.error && <ErrorNotice error={upload.error} />}
    </div>
  )
}
