import { useEffect, useRef, useState, type FormEvent } from 'react'
import type { RejectReason } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Button } from '../shared/ui/Button'
import { Icon } from '../shared/ui/Icon'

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
  onReject: (reason: RejectReason, note: string, evalNote: string) => void
  onClose: () => void
}

export function RejectDialog({ pending, onReject, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [reason, setReason] = useState<RejectReason | null>(null)
  const [note, setNote] = useState('')
  const [evalNote, setEvalNote] = useState('')
  const needsNote = reason === 'other'
  const canSubmit = reason !== null && (!needsNote || note.trim().length > 0)

  useEffect(() => {
    dialog.current?.showModal()
  }, [])

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (reason && canSubmit) onReject(reason, note.trim(), evalNote.trim())
  }

  return (
    <dialog
      ref={dialog}
      onClose={onClose}
      className="fade-in m-auto w-full max-w-md rounded-3xl p-0 text-navy shadow-md backdrop:bg-navy/35"
    >
      <form onSubmit={submit} className="grid gap-5 p-6 sm:p-7">
        <div className="flex items-start gap-3">
          <span className="grid size-10 flex-none place-items-center rounded-2xl bg-error/10 text-error">
            <Icon name="x" size={19} />
          </span>
          <div className="grid gap-0.5">
            <h2 className="text-[22px] leading-tight font-semibold tracking-[-0.03em]">
              {t('reject.title')}
            </h2>
            <p className="text-sm text-steel">{t('reject.lead')}</p>
          </div>
        </div>
        <fieldset className="grid gap-1.5">
          <legend className="mb-2 text-sm font-semibold">{t('reject.reasonLabel')}</legend>
          {REASONS.map((option) => (
            <label
              key={option.value}
              className={`press flex min-h-11 cursor-pointer items-center gap-3 rounded-xl border px-3.5 text-[15px] ${
                reason === option.value
                  ? 'border-navy bg-navy/[0.03] font-medium'
                  : 'border-sand hover:border-fog'
              }`}
            >
              <input
                type="radio"
                name="reason"
                value={option.value}
                checked={reason === option.value}
                onChange={() => setReason(option.value)}
                className="size-4 accent-navy"
              />
              {option.label}
            </label>
          ))}
        </fieldset>
        <label className="grid gap-1.5 text-sm">
          <span className="font-semibold">
            {needsNote ? t('reject.noteRequired') : t('reject.noteOptional')}
          </span>
          <textarea
            value={note}
            maxLength={NOTE_MAX}
            rows={3}
            onChange={(event) => setNote(event.target.value)}
            className="w-full rounded-xl border border-fog px-4 py-3 text-base focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy"
          />
        </label>
        <label className="grid gap-1.5 text-sm">
          <span className="font-semibold">{t('evalNote.label')}</span>
          <span className="text-steel">{t('evalNote.hint')}</span>
          <textarea
            value={evalNote}
            maxLength={NOTE_MAX}
            rows={2}
            onChange={(event) => setEvalNote(event.target.value)}
            className="w-full rounded-xl border border-fog px-4 py-3 text-base focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy"
          />
        </label>
        <div className="flex justify-end gap-2 border-t border-sand pt-4">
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
