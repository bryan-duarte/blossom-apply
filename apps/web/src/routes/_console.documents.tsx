import { createFileRoute } from '@tanstack/react-router'
import { AdminOnly } from '../console/AdminOnly'
import { DocumentsPage } from '../rules/DocumentsPage'

export const Route = createFileRoute('/_console/documents')({
  component: () => (
    <AdminOnly>
      <DocumentsPage />
    </AdminOnly>
  ),
})
