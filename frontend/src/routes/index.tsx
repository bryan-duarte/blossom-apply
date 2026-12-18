import { createFileRoute, redirect } from '@tanstack/react-router'
import { homePath } from '../shared/actor/guard'

export const Route = createFileRoute('/')({
  beforeLoad: () => {
    throw redirect({ to: homePath() })
  },
})
