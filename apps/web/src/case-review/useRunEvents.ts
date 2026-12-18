import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { api, API_URL } from '../shared/api/http'
import type { EventsTicket, RunEvent, RunEventType } from '../shared/api/types'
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
    let source: EventSource | null = null
    let stopped = false

    // EventSource cannot send headers, so the stream uses a short ticket for this run. When
    // the ticket ends and the browser cannot reconnect, ask for a new one.
    const connect = async () => {
      const { ticket } = await api<EventsTicket>(`/runs/${runId}/events/ticket`, {
        method: 'POST',
      })
      if (stopped) return
      source = new EventSource(
        `${API_URL}/runs/${runId}/events?${new URLSearchParams({ ticket }).toString()}`,
      )
      EVENT_TYPES.forEach((type) => source?.addEventListener(type, onEvent))
      source.onerror = () => {
        if (source?.readyState === EventSource.CLOSED && !stopped) void connect()
      }
    }

    const onEvent = (message: MessageEvent<string>) => {
      const event = JSON.parse(message.data) as RunEvent
      queryClient.setQueryData<RunEvent[]>(caseKeys.runEvents(runId), (previous = []) =>
        previous.some((known) => known.id === event.id) ? previous : [...previous, event],
      )
      if (event.type === 'run_finished') {
        stopped = true
        source?.close()
        void queryClient.invalidateQueries({ queryKey: caseKeys.detail(caseId) })
        void queryClient.invalidateQueries({ queryKey: caseKeys.queue() })
        void queryClient.invalidateQueries({ queryKey: caseKeys.agentMessages(caseId) })
      }
    }

    void connect()
    return () => {
      stopped = true
      source?.close()
    }
  }, [caseId, runId, queryClient])
}
