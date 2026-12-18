import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useEffect, useEffectEvent, useRef, type FormEvent } from 'react'
import type { AccountTransaction } from '../shared/api/types'
import { money, shortDay } from '../shared/format'
import { t } from '../shared/i18n/t'
import { useDraft } from '../shared/test-mode/draft-context'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { inboxKeys, sendMessageMutation } from './api'

const BODY_MAX = 2000

type Props = { fee: AccountTransaction | null; onClose: () => void; onSent: () => void }

// Not a modal <dialog>: the test ribbon above it must stay usable to fill sample messages.
export function Composer({ fee, onClose, onSent }: Props) {
  const queryClient = useQueryClient()
  const draft = useDraft()
  const field = useRef<HTMLTextAreaElement>(null)
  const send = useMutation({
    ...sendMessageMutation,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: inboxKeys.all })
      onSent()
    },
  })
  const body = draft.text.trim()

  const onKey = useEffectEvent((event: KeyboardEvent) => {
    if (event.key === 'Escape') onClose()
  })

  useEffect(() => {
    field.current?.focus()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (!body) return
    send.mutate({
      subject: fee
        ? t('member.subjectFee').replace('{date}', shortDay(fee.date))
        : t('member.subjectGeneral'),
      body,
      transaction_id: fee?.id ?? null,
    })
  }

  return (
    <div className="fixed inset-x-0 top-(--ribbon-height,0px) bottom-0 z-30 grid place-items-end overflow-y-auto bg-navy/35 sm:place-items-center sm:p-4">
      <form
        role="dialog"
        aria-modal="true"
        aria-labelledby="composer-title"
        onSubmit={submit}
        className="slide-up grid w-full gap-4 rounded-t-3xl bg-white p-6 shadow-md sm:max-w-[520px] sm:rounded-3xl sm:p-7"
      >
        <h2 id="composer-title" className="text-2xl font-semibold tracking-[-0.03em]">
          {fee ? t('member.refundTitle') : t('member.generalTitle')}
        </h2>
        {fee && (
          <div className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-3 rounded-2xl bg-clay px-4 py-3.5">
            <span className="text-sm text-steel">{fee.description}</span>
            <span className="row-span-2 self-center text-xl font-bold tracking-[-0.03em] tabular-nums">
              {money(fee.amount)}
            </span>
            <span className="text-sm text-steel">{shortDay(fee.date)}</span>
          </div>
        )}
        <label className="grid gap-1.5">
          <span className="text-sm font-medium">{t('member.message')}</span>
          <textarea
            ref={field}
            rows={5}
            maxLength={BODY_MAX}
            value={draft.text}
            placeholder={t('member.messageHint')}
            onChange={(event) => draft.setText(event.target.value)}
            className="w-full rounded-xl border border-fog px-4 py-3 text-base leading-relaxed focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy"
          />
        </label>
        <p className="text-sm text-steel">{t('member.composerNote')}</p>
        {send.error && <ErrorNotice error={send.error} />}
        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="quiet" onClick={onClose}>
            {t('common.cancel')}
          </Button>
          <Button variant="accent" type="submit" pending={send.isPending} disabled={!body}>
            {send.isPending ? t('member.sending') : t('member.send')}
          </Button>
        </div>
      </form>
    </div>
  )
}
