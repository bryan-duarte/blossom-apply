import { useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import type { CaseDetail } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon } from '../shared/ui/Icon'
import { agentMessagesQuery, useAskAgent } from './api'
import { canAskAgent } from './labels'
import { MaskedText } from './MaskedText'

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
    <div className="grid gap-4">
      {exchanges.isError && <ErrorNotice error={exchanges.error} />}
      {exchanges.data?.length === 0 && <p className="text-sm text-steel">{t('chat.empty')}</p>}
      {exchanges.data && exchanges.data.length > 0 && (
        <ul className="grid gap-4" aria-live="polite">
          {exchanges.data.map((exchange) => (
            <li key={exchange.run_id} className="slide-up grid gap-2 text-sm">
              <p className="max-w-[85%] justify-self-end rounded-2xl rounded-br-md bg-navy px-3.5 py-2.5 text-white">
                <MaskedText text={exchange.question} tone="dark" />
              </p>
              <div className="flex max-w-[92%] items-start gap-2">
                <span className="mt-1 grid size-6 flex-none place-items-center rounded-full bg-clay text-navy">
                  <Icon name="sparkles" size={13} />
                </span>
                <p
                  className={`rounded-2xl rounded-tl-md bg-clay px-3.5 py-2.5 leading-relaxed ${
                    exchange.answer ? '' : 'text-steel'
                  }`}
                >
                  {exchange.answer ??
                    (exchange.status === 'failed' ? t('chat.failed') : t('chat.answering'))}
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
      <form onSubmit={submit} className="relative">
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
          className="min-h-12 w-full rounded-full border border-fog bg-white pr-14 pl-5 text-[15px] placeholder:text-ash hover:border-steel focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy disabled:border-sand disabled:bg-clay/50"
        />
        <Button
          type="submit"
          variant="primary"
          size="sm"
          aria-label={t('chat.send')}
          pending={ask.isPending}
          disabled={!enabled || !question.trim()}
          className="absolute top-1.5 right-1.5 w-9 px-0!"
        >
          <Icon name="send" size={16} />
        </Button>
      </form>
      {ask.error && <ErrorNotice error={ask.error} />}
    </div>
  )
}
