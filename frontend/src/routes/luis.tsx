import { createFileRoute, Outlet } from '@tanstack/react-router'
import { requireArea } from '../shared/actor/guard'

export const Route = createFileRoute('/luis')({
  beforeLoad: requireArea('staff'),
  component: Outlet,
})
