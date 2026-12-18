export const en = {
  'nav.member': 'Messages',
  'nav.review': 'Cases',
  'nav.rules': 'Rules',
  'actor.label': 'Signed in as',
  'actor.member': 'Ana',
  'actor.luis': 'Luis',
  'actor.supervisor': 'Supervisor',
  'member.title': 'Messages',
  'review.title': 'Cases to review',
  'rules.title': 'Refund rules and documents',
  'status.apiUp': 'Service available',
  'status.apiDown': 'Service not available',
  'placeholder.soon': 'This view is in progress.',
  'error.generic': 'Something went wrong. Please try again.',
  'error.network': 'We could not reach the service. Check your connection and try again.',
} as const

export type MessageKey = keyof typeof en
