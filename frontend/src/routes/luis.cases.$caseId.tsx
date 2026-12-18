import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/luis/cases/$caseId')({
  component: CasePlaceholder,
})

function CasePlaceholder() {
  return null
}
