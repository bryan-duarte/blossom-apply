import { useQuery } from '@tanstack/react-query'
import type { PipelineProgress } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { Icon } from '../shared/ui/Icon'
import { progressQuery } from './api'

// Member words for each assistant tool. The run events give the tool names.
const TOOL_LABELS: Record<string, string> = {
  get_case: t('member.tool.get_case'),
  list_fee_day_transactions: t('member.tool.list_fee_day_transactions'),
  get_refund_history: t('member.tool.get_refund_history'),
  get_member_standing: t('member.tool.get_member_standing'),
  get_refund_rules: t('member.tool.get_refund_rules'),
  task: t('member.tool.task'),
  search_policies: t('member.tool.search_policies'),
  create_refund_request: t('member.tool.create_refund_request'),
  hand_off_to_person: t('member.tool.hand_off_to_person'),
}

const toolLabel = (tool: string) => TOOL_LABELS[tool] ?? t('member.live.working')

// What runs now, or null when nothing runs and the request waits for a person or is done.
function currentLabel(progress: PipelineProgress): string | null {
  if (progress.stage === 'screening') return t('member.live.screening')
  if (progress.stage !== 'investigating') return null
  return progress.current_tool ? toolLabel(progress.current_tool) : t('member.live.thinking')
}

function Pulse() {
  return (
    <span
      aria-hidden
      className="size-4 flex-none animate-pulse rounded-full border-[1.5px] border-navy"
    />
  )
}

type Props = { conversationId: number; variant?: 'line' | 'steps' }

// The live state of the request pipeline: the safety check, each assistant step, then the team.
export function LiveStatus({ conversationId, variant = 'line' }: Props) {
  const progress = useQuery(progressQuery(conversationId)).data
  if (!progress || progress.stage === 'closed') return null
  const now = currentLabel(progress)

  if (variant === 'line') {
    return (
      <p className="flex items-center gap-2 text-sm text-navy" role="status">
        {now ? <Pulse /> : <Icon name="clock" size={15} className="flex-none" />}
        {now ?? t('member.live.withTeam')}
      </p>
    )
  }

  return (
    <ol className="grid gap-2" aria-live="polite">
      {progress.finished_tools.map((tool) => (
        <li key={tool} className="slide-up flex items-center gap-2.5 text-sm">
          <span className="grid size-4 flex-none place-items-center rounded-full bg-clay text-navy">
            <Icon name="check" size={10} strokeWidth={3} />
          </span>
          {toolLabel(tool)}
        </li>
      ))}
      <li className="slide-up flex items-center gap-2.5 text-sm font-medium" role="status">
        {now ? <Pulse /> : <Icon name="clock" size={16} className="flex-none" />}
        {now ?? t('member.live.withTeam')}
      </li>
    </ol>
  )
}
