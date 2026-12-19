import { useState } from 'react'
import type { CaseStatus, CaseSummary } from '../shared/api/types'

type Tracked = {
  source: unknown
  scope: string
  statuses: Map<string, CaseStatus> | null
  fresh: string[]
  changes: Record<string, number>
}

export type Arrivals = {
  // Cases that came in after the list first loaded, newest first, until the person opens them.
  fresh: string[]
  // How many times each case changed status while the list was open.
  changes: Record<string, number>
  seen: (caseId: string) => void
}

// Compares each new copy of the list with the last one. `source` is the query data, which
// keeps its identity until a fetch brings new data. A new `scope` (another list) starts over.
export function useArrivals(source: unknown, scope: string, cases: CaseSummary[]): Arrivals {
  const [state, setState] = useState<Tracked>({
    source: undefined,
    scope,
    statuses: null,
    fresh: [],
    changes: {},
  })

  if (source && (source !== state.source || scope !== state.scope)) {
    const before = scope === state.scope ? state.statuses : null
    const statuses = new Map(before)
    const added: string[] = []
    const changes = before ? { ...state.changes } : {}
    for (const summary of cases) {
      const previous = before?.get(summary.id)
      if (before && previous === undefined) added.push(summary.id)
      if (previous !== undefined && previous !== summary.status) {
        changes[summary.id] = (changes[summary.id] ?? 0) + 1
      }
      statuses.set(summary.id, summary.status)
    }
    setState({
      source,
      scope,
      statuses,
      fresh: before ? [...added, ...state.fresh] : [],
      changes,
    })
  }

  const seen = (caseId: string) =>
    setState((current) => ({ ...current, fresh: current.fresh.filter((id) => id !== caseId) }))

  return { fresh: state.fresh, changes: state.changes, seen }
}
