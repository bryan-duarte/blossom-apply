import { createFileRoute } from '@tanstack/react-router'
import { MemberHome } from '../member-inbox/MemberHome'
import { requireArea } from '../shared/actor/guard'

export const Route = createFileRoute('/ana')({
  beforeLoad: requireArea('member'),
  component: MemberHome,
})
