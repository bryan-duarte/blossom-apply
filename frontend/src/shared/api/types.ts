export type MemberStatusStep = 'received' | 'in_review' | 'answered'

export type MemberMessage = {
  author: 'member' | 'credit_union'
  body: string
  created_at: string
}

export type MemberConversationSummary = {
  id: number
  subject: string
  step: MemberStatusStep
  created_at: string
}

export type MemberConversation = MemberConversationSummary & { messages: MemberMessage[] }

export type CaseStatus =
  | 'screening'
  | 'blocked'
  | 'needs_triage'
  | 'out_of_scope'
  | 'ready'
  | 'investigating'
  | 'awaiting_decision'
  | 'awaiting_supervisor'
  | 'refund_pending'
  | 'manual_review'
  | 'resolved'

export type RiskLevel = 'low' | 'review' | 'high'

export type CaseSummary = {
  id: string
  member_label: string
  subject: string
  status: CaseStatus
  risk_level: RiskLevel
  amount_in_question: string | null
  waiting_since: string
}

export type ReasonView = { code: string; message: string }

export type ScreeningView = {
  topic: string | null
  topic_probability: number
  risk_level: RiskLevel
  injection_detected: boolean
  reasons: ReasonView[]
  personal_data_masked: string[]
}

export type RunStatus = 'queued' | 'running' | 'succeeded' | 'handed_off' | 'failed'

export type RunSummary = {
  id: string
  kind: 'investigation' | 'follow_up'
  status: RunStatus
  is_active: boolean
  question: string | null
  outcome_reason: string | null
  started_at: string
  finished_at: string | null
}

export type RunEventType =
  | 'run_started'
  | 'step'
  | 'tool_called'
  | 'tool_finished'
  | 'model_called'
  | 'agent_message'
  | 'run_finished'

export type RunEvent = {
  id: number
  run_id: string
  type: RunEventType
  title: string
  payload: Record<string, unknown>
  created_at: string
}

export type TransactionKind = 'fee' | 'payment' | 'deposit' | 'refund'

export type TransactionView = {
  id: number
  date: string
  description: string
  amount: string
  balance_after: string
  posting_ref: string
  kind: TransactionKind
}

export type CheckView = {
  source: 'rule' | 'evidence_check' | 'citation'
  check_id: string
  effect: 'pass' | 'review' | 'block' | 'not_run'
  reason_code: string | null
  requires_supervisor: boolean
  message: string | null
}

export type CitationView = {
  chunk_id: number
  document_title: string
  heading: string
  quote: string
}

export type RequestStatus =
  'pending_review' | 'awaiting_supervisor' | 'approved' | 'rejected' | 'superseded'

export type RefundRequestView = {
  id: string
  case_id: string
  status: RequestStatus
  recommendation: 'refund' | 'decline'
  amount: string
  fees: TransactionView[]
  timeline: TransactionView[]
  refund_history: TransactionView[]
  standing: { has_unpaid_debts: boolean; fraud_flag: boolean; refunds_last_12_months: number }
  rule_verdict: 'pass' | 'review' | 'block'
  rule_results: CheckView[]
  rules_version: number
  rules_changed_since: boolean
  citations: CitationView[]
  checks: CheckView[]
  summary: string
  draft_reply: string
  final_reply: string | null
  requires_supervisor: boolean
  agent_confidence: number
  version: number
  created_at: string
}

export type RejectReason =
  | 'wrong_fee_identified'
  | 'policy_misapplied'
  | 'evidence_insufficient'
  | 'member_not_eligible'
  | 'suspected_fraud'
  | 'other'

export type DecisionView = {
  id: string
  actor_role: 'luis' | 'supervisor'
  action: 'approve' | 'reject'
  reason_code: RejectReason | null
  note: string | null
  reply_edited: boolean
  created_at: string
}

export type CaseDetail = CaseSummary & {
  masked_message: string | null
  language: string | null
  screening: ScreeningView
  attention_reason: string | null
  latest_run: RunSummary | null
  refund_request: RefundRequestView | null
  decisions: DecisionView[]
}

export type DecisionCommand = {
  action: 'approve' | 'reject'
  request_id: string
  expected_version: number
  final_reply: string
  reason_code?: RejectReason
  note?: string
  acknowledged_rule_change?: boolean
}

export type DecisionResult = {
  decision_id: string
  request_status: RequestStatus
  case_status: CaseStatus
  message: string
}

export type RunAccepted = { run_id: string; status: RunStatus }

export type AgentExchange = {
  run_id: string
  question: string
  answer: string | null
  status: RunStatus
  asked_at: string
}

export type RuleValues = {
  max_refunds_per_12_months: number
  luis_approval_limit: string
  min_agent_confidence: number
  refundable_fee_descriptions: string[]
  same_day_deposit_window_days: number
}

export type RuleSet = {
  version: number
  values: RuleValues
  created_by: string
  created_at: string
}

export type RuleSetsView = { active: RuleSet; history: RuleSet[] }

export type PolicyDocumentView = {
  id: string
  title: string
  file_type: 'md' | 'txt' | 'pdf'
  status: 'processing' | 'ready' | 'failed'
  error: string | null
  chunk_count: number
  created_by: string
  created_at: string
}
