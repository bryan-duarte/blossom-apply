import { createFileRoute } from '@tanstack/react-router'
import { ConsoleShell } from '../console/ConsoleShell'
import { requireArea } from '../shared/actor/guard'

export const Route = createFileRoute('/_console')({
  beforeLoad: requireArea('staff'),
  component: ConsoleShell,
})
