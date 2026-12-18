import { createFileRoute } from '@tanstack/react-router'
import { RequestsPage } from '../member-inbox/RequestsPage'

export const Route = createFileRoute('/ana/requests')({
  component: RequestsPage,
})
