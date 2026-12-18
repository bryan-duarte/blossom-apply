import { useEffect, useRef, useState, type FormEvent } from 'react'
import type { RejectReason } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Button } from '../shared/ui/Button'

const REASONS: { value: RejectReason; label: string }[] = [
  { value: 'wrong_fee_identified', label: t('reject.wrongFee') },
  { value: 'policy_misapplied', label: t('reject.policy') },
  { value: 'evidence_insufficient', label: t('reject.evidence') },
  { value: 'member_not_eligible', label: t('reject.notEligible') },
  { value: 'suspected_fraud', label: t('reject.fraud') },
  { value: 'other', label: t('reject.other') },
]
const NOTE_MAX = 500

type Props = {
  pending: boolean
  onReject: (reason: RejectReason, note: string) => void
  onClose: () => void
}

export function RejectDialog({ pending, onReject, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [reason, setReason] = useState<RejectReason | null>(null)
  const [note, setNote] = useState('')
  const needsNote = reason === 'other'
  const canSubmit = reason !== null && (!needsNote || note.trim().length > 0)

  useEffect(() => {
    dialog.current?.showModal()
  }, [])

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (reason && canSubmit) onReject(reason, note.trim())
  }

  return (
    <dialog
      ref={dialog}
      onClose={onClose}
      className="fade-in m-auto w-full max-w-md rounded-lg p-0 shadow-xl backdrop:bg-navy/30"
    >
      <form onSubmit={submit} className="space-y-4 p-6">
        <h2 className="text-lg font-semibold">{t('reject.title')}</h2>
        <fieldset className="space-y-2">
          <legend className="mb-2 text-sm text-navy/70">{t('reject.reasonLabel')}</legend>
          {REASONS.map((option) => (
            <label key={option.value} className="flex items-center gap-2 text-sm">
              <input
                type="radio"
                name="reason"
                value={option.value}
                checked={reason === option.value}
                onChange={() => setReason(option.value)}
                className="accent-navy"
              />
              {option.label}
            </label>
          ))}
        </fieldset>
        <label className="block space-y-1 text-sm">
          <span>{needsNote ? t('reject.noteRequired') : t('reject.noteOptional')}</span>
          <textarea
            value={note}
            maxLength={NOTE_MAX}
            rows={3}
            onChange={(event) => setNote(event.target.value)}
            className="w-full rounded-md border border-navy/20 px-3 py-2 focus-visible:outline-2 focus-visible:outline-navy"
          />
        </label>
        <div className="flex justify-end gap-2">
          <Button variant="quiet" onClick={() => dialog.current?.close()}>
            {t('common.cancel')}
          </Button>
          <Button variant="primary" type="submit" disabled={!canSubmit} pending={pending}>
            {t('reject.submit')}
          </Button>
        </div>
      </form>
    </dialog>
  )
}
