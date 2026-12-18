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
      className="fade-in m-auto w-full max-w-md rounded-3xl p-0 text-navy shadow-md backdrop:bg-navy/35"
    >
      <form onSubmit={submit} className="space-y-4 p-6 sm:p-7">
        <h2 className="text-2xl font-semibold tracking-[-0.03em]">{t('reject.title')}</h2>
        <fieldset className="space-y-2">
          <legend className="mb-2 text-sm font-medium">{t('reject.reasonLabel')}</legend>
          {REASONS.map((option) => (
            <label key={option.value} className="flex min-h-9 items-center gap-2.5 text-[15px]">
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
            className="w-full rounded-xl border border-fog px-4 py-3 text-base focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy"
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
