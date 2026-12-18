import { createFileRoute } from '@tanstack/react-router'
import { ActivityPage } from '../member-inbox/ActivityPage'

export const Route = createFileRoute('/ana/')({
  component: ActivityPage,
})
