import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { t } from '../shared/i18n/t'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { inboxKeys, sendMessageMutation } from './api'

const SUBJECT_MAX = 120
const BODY_MAX = 2000

type Props = { onSent: (conversationId: number) => void; onCancel: () => void }

export function NewMessageForm({ onSent, onCancel }: Props) {
  const queryClient = useQueryClient()
  const [subject, setSubject] = useState('')
  const [body, setBody] = useState('')
  const send = useMutation({
    ...sendMessageMutation,
    onSuccess: (conversation) => {
      queryClient.setQueryData(inboxKeys.thread(conversation.id), conversation)
      void queryClient.invalidateQueries({ queryKey: inboxKeys.all })
      onSent(conversation.id)
    },
  })
  const isComplete = subject.trim().length > 0 && body.trim().length > 0

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (isComplete) send.mutate({ subject: subject.trim(), body: body.trim() })
  }

  return (
    <form onSubmit={submit} className="slide-up space-y-4">
      <h2 className="text-lg font-semibold">{t('member.newMessage')}</h2>
      <label className="block space-y-1 text-sm">
        <span>{t('member.subject')}</span>
        <input
          value={subject}
          maxLength={SUBJECT_MAX}
          onChange={(event) => setSubject(event.target.value)}
          className="w-full rounded-md border border-navy/20 bg-white px-3 py-2 focus-visible:outline-2 focus-visible:outline-navy"
          placeholder={t('member.subjectHint')}
          required
        />
      </label>
      <label className="block space-y-1 text-sm">
        <span>{t('member.message')}</span>
        <textarea
          value={body}
          maxLength={BODY_MAX}
          rows={5}
          onChange={(event) => setBody(event.target.value)}
          className="w-full rounded-md border border-navy/20 bg-white px-3 py-2 focus-visible:outline-2 focus-visible:outline-navy"
          placeholder={t('member.messageHint')}
          required
        />
      </label>
      {send.error && <ErrorNotice error={send.error} />}
      <div className="flex justify-end gap-2">
        <Button variant="quiet" onClick={onCancel}>
          {t('common.cancel')}
        </Button>
        <Button variant="primary" type="submit" pending={send.isPending} disabled={!isComplete}>
          {send.isPending ? t('member.sending') : t('member.send')}
        </Button>
      </div>
    </form>
  )
}
