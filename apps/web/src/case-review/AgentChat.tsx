import { useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import type { CaseDetail } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { agentMessagesQuery, useAskAgent } from './api'
import { canAskAgent } from './labels'

const QUESTION_MAX = 500

export function AgentChat({ detail }: { detail: CaseDetail }) {
  const exchanges = useQuery(agentMessagesQuery(detail.id))
  const ask = useAskAgent(detail.id)
  const [question, setQuestion] = useState('')
  const runIsActive = detail.latest_run?.is_active ?? false
  const enabled = canAskAgent(detail.status, runIsActive)

  const submit = (event: FormEvent) => {
    event.preventDefault()
    const text = question.trim()
    if (!text) return
    ask.mutate(text, { onSuccess: () => setQuestion('') })
  }

  return (
    <div className="space-y-3">
      {exchanges.isError && <ErrorNotice error={exchanges.error} />}
      <ul className="space-y-3" aria-live="polite">
        {exchanges.data?.map((exchange) => (
          <li key={exchange.run_id} className="slide-up space-y-1 text-sm">
            <p className="font-medium">{exchange.question}</p>
            <p className="text-steel">
              {exchange.answer ??
                (exchange.status === 'failed' ? t('chat.failed') : t('chat.answering'))}
            </p>
          </li>
        ))}
      </ul>
      <form onSubmit={submit} className="flex gap-2">
        <label htmlFor="agent-question" className="sr-only">
          {t('chat.label')}
        </label>
        <input
          id="agent-question"
          value={question}
          maxLength={QUESTION_MAX}
          disabled={!enabled}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder={enabled ? t('chat.placeholder') : t('chat.disabled')}
          className="min-h-11 flex-1 rounded-xl border border-fog bg-white px-4 text-base focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy disabled:border-sand disabled:bg-clay/50"
        />
        <Button type="submit" pending={ask.isPending} disabled={!enabled || !question.trim()}>
          {t('chat.send')}
        </Button>
      </form>
      {ask.error && <ErrorNotice error={ask.error} />}
    </div>
  )
}
