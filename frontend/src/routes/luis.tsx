import { createFileRoute } from '@tanstack/react-router'
import { CaseReview } from '../case-review/CaseReview'

export const Route = createFileRoute('/luis')({
  component: CaseReview,
})
