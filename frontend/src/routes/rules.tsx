import { createFileRoute } from '@tanstack/react-router'
import { RulesPage } from '../rules/RulesPage'
import { requireArea } from '../shared/actor/guard'

export const Route = createFileRoute('/rules')({
  beforeLoad: requireArea('staff'),
  component: RulesPage,
})
