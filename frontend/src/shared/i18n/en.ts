export const en = {
  'nav.member': 'Ana',
  'nav.review': 'Luis',
  'nav.rules': 'Rules',
  'member.title': 'Messages',
  'review.title': 'Cases to review',
  'rules.title': 'Refund rules and documents',
  'status.apiUp': 'Service available',
  'status.apiDown': 'Service not available',
  'placeholder.soon': 'This view is in progress.',
} as const

export type MessageKey = keyof typeof en
