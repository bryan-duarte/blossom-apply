import { createFileRoute } from '@tanstack/react-router'
import { caseQuery } from '../case-review/api'
import { CasePage } from '../case-review/CasePage'

export const Route = createFileRoute('/_console/luis/cases/$caseId')({
  loader: ({ context, params }) => context.queryClient.prefetchQuery(caseQuery(params.caseId)),
  component: CaseRoute,
})

function CaseRoute() {
  const { caseId } = Route.useParams()
  return <CasePage key={caseId} caseId={caseId} />
}
