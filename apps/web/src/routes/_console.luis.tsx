import { createFileRoute } from '@tanstack/react-router'
import { CaseWorkspace } from '../case-review/CaseWorkspace'
import { validateQueueSearch, type QueueSearch } from '../case-review/search'

export const Route = createFileRoute('/_console/luis')({
  validateSearch: validateQueueSearch,
  component: WorkspaceRoute,
})

function WorkspaceRoute() {
  const search = Route.useSearch()
  const navigate = Route.useNavigate()
  const update = (next: Partial<QueueSearch>) =>
    void navigate({ search: (previous) => ({ ...previous, ...next }), replace: true })
  return <CaseWorkspace search={search} onSearch={update} />
}
