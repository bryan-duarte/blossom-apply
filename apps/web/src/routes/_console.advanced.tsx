import { createFileRoute } from '@tanstack/react-router'
import { AdvancedPage } from '../advanced/AdvancedPage'
import { AdminOnly } from '../console/AdminOnly'

export const Route = createFileRoute('/_console/advanced')({
  component: () => (
    <AdminOnly>
      <AdvancedPage />
    </AdminOnly>
  ),
})
