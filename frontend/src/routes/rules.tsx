import { createFileRoute } from '@tanstack/react-router'
import { RulesPage } from '../rules/RulesPage'

export const Route = createFileRoute('/rules')({
  component: RulesPage,
})
