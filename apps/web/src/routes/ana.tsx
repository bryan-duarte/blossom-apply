import { createFileRoute } from '@tanstack/react-router'
import { MemberShell } from '../member-inbox/MemberShell'
import { requireArea } from '../shared/actor/guard'

export const Route = createFileRoute('/ana')({
  beforeLoad: requireArea('member'),
  component: MemberShell,
})
