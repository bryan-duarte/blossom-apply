import { createFileRoute } from '@tanstack/react-router'
import { AdminOnly } from '../console/AdminOnly'
import { RulesPage } from '../rules/RulesPage'

export const Route = createFileRoute('/_console/rules')({
  component: () => (
    <AdminOnly>
      <RulesPage />
    </AdminOnly>
  ),
})
