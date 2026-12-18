import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { actorQuery } from '../shared/actor/store'
import { sessionToken } from '../shared/session/store'
import { API_URL } from '../shared/api/http'
import type { RunEvent, RunEventType } from '../shared/api/types'
import { caseKeys } from './api'

const EVENT_TYPES: RunEventType[] = [
  'run_started',
  'step',
  'tool_called',
  'tool_finished',
  'model_called',
  'agent_message',
  'run_finished',
]

export function useRunEvents(caseId: string, runId: string | undefined) {
  const queryClient = useQueryClient()

  useEffect(() => {
    if (!runId) return
    const source = new EventSource(
      `${API_URL}/runs/${runId}/events?${actorQuery()}&session=${sessionToken() ?? ''}`,
    )

    const onEvent = (message: MessageEvent<string>) => {
      const event = JSON.parse(message.data) as RunEvent
      queryClient.setQueryData<RunEvent[]>(caseKeys.runEvents(runId), (previous = []) =>
        previous.some((known) => known.id === event.id) ? previous : [...previous, event],
      )
      if (event.type === 'run_finished') {
        source.close()
        void queryClient.invalidateQueries({ queryKey: caseKeys.detail(caseId) })
        void queryClient.invalidateQueries({ queryKey: caseKeys.queue() })
        void queryClient.invalidateQueries({ queryKey: caseKeys.agentMessages(caseId) })
      }
    }

    EVENT_TYPES.forEach((type) => source.addEventListener(type, onEvent))
    return () => source.close()
  }, [caseId, runId, queryClient])
}
