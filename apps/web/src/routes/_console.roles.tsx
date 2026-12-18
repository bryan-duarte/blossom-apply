import { createFileRoute } from '@tanstack/react-router'
import { AdminOnly } from '../console/AdminOnly'
import { RolesPage } from '../roles/RolesPage'

export const Route = createFileRoute('/_console/roles')({
  component: () => (
    <AdminOnly>
      <RolesPage />
    </AdminOnly>
  ),
})
