import { createFileRoute } from '@tanstack/react-router'
import { MemberInbox } from '../member-inbox/MemberInbox'

export const Route = createFileRoute('/ana')({
  component: MemberInbox,
})
