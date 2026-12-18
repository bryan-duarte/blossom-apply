import { createFileRoute } from '@tanstack/react-router'
import { MemberInbox } from '../member-inbox/MemberInbox'
import { requireArea } from '../shared/actor/guard'

export const Route = createFileRoute('/ana')({
  beforeLoad: requireArea('member'),
  component: MemberInbox,
})
