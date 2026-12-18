// API types come from the backend's OpenAPI schema (packages/api-client).
// After an API change, run `pnpm generate` and the type checker shows every place to update.
import type { Schema } from '@blossom/api-client'

export type MemberStatusStep = Schema<'MemberStatusStep'>
export type MemberMessage = Schema<'MemberMessage'>
export type MemberConversationSummary = Schema<'MemberConversationSummary'>
export type MemberConversation = Schema<'MemberConversation'>
export type PipelineProgress = Schema<'PipelineProgress'>

export type CaseStatus = Schema<'CaseStatus'>
export type RiskLevel = Schema<'RiskLevel'>
export type CaseSummary = Schema<'CaseSummary'>
export type CasePage = Schema<'CasePage'>
export type ReasonView = Schema<'ReasonView'>
export type ScreeningView = Schema<'ScreeningView'>

export type RunStatus = Schema<'RunStatus'>
export type RunSummary = Schema<'RunSummary'>

export type TransactionView = Schema<'TransactionView'>
export type TransactionKind = TransactionView['kind']
export type CheckView = Schema<'CheckView'>
export type CitationView = Schema<'CitationView'>
export type RequestStatus = Schema<'RequestStatus'>
export type RefundRequestView = Schema<'RefundRequestView'>
export type RejectReason = Schema<'RejectReason'>
export type DecisionView = Schema<'DecisionView'>
export type CaseDetail = Schema<'CaseDetail'>
export type AiUsageSummary = Schema<'AiUsageSummary'>
export type AiUsageLine = Schema<'AiUsageLine'>
export type ModelComparison = Schema<'ModelComparison'>
export type VariantSummary = Schema<'VariantSummary'>
export type StepCost = Schema<'StepCost'>
export type AiStep = Schema<'AiStep'>
// The API gives acknowledged_rule_change a default, so a request can leave it out.
export type DecisionCommand = Omit<Schema<'DecisionCommand'>, 'acknowledged_rule_change'> & {
  acknowledged_rule_change?: boolean
}
export type DecisionResult = Schema<'DecisionResult'>

export type RunAccepted = Schema<'RunAccepted'>
export type AgentExchange = Schema<'AgentExchange'>

export type RuleValues = Schema<'RuleValues-Output'>
export type RuleSet = Schema<'RuleSet'>
export type RuleSetsView = Schema<'RuleSetsView'>
export type PolicyDocumentView = Schema<'PolicyDocumentView'>

export type MemberAccount = Schema<'MemberAccount'>
export type AccountTransaction = Schema<'AccountTransaction'>
export type NewMessage = Schema<'NewMessage'>

export type StaffMember = Schema<'StaffMember'>
export type EventsTicket = Schema<'EventsTicket'>
export type StaffRole = Schema<'StaffRole'>

// Run events arrive over SSE, so they are not in the OpenAPI schema.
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
