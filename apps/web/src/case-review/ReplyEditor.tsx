import { t } from '../shared/i18n/t'
import { Badge } from '../shared/ui/Badge'
import { Icon } from '../shared/ui/Icon'

const REPLY_MAX = 1200

type Props = { draft: string; value: string; onChange: (reply: string) => void; readOnly: boolean }

export function ReplyEditor({ draft, value, onChange, readOnly }: Props) {
  const isEdited = value.trim() !== draft.trim()
  return (
    <div className="grid gap-2">
      <label htmlFor="reply" className="sr-only">
        {t('reply.label')}
      </label>
      <textarea
        id="reply"
        value={value}
        readOnly={readOnly}
        maxLength={REPLY_MAX}
        rows={6}
        onChange={(event) => onChange(event.target.value)}
        className="w-full rounded-xl border border-fog bg-white px-4 py-3 text-base leading-relaxed hover:border-steel focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy read-only:border-sand read-only:bg-clay/50 read-only:hover:border-sand"
      />
      <div className="flex min-h-8 flex-wrap items-center gap-2 text-[13px] text-steel">
        {isEdited ? (
          <Badge icon="edit">{t('reply.edited')}</Badge>
        ) : (
          <span className="flex items-center gap-1.5">
            <Icon name="sparkles" size={14} />
            {t('reply.draftBy')}
          </span>
        )}
        {isEdited && !readOnly && (
          <button
            type="button"
            onClick={() => onChange(draft)}
            className="press flex min-h-8 items-center gap-1.5 rounded-full px-3 font-medium text-navy hover:bg-clay focus-visible:outline-2 focus-visible:outline-navy"
          >
            <Icon name="undo" size={14} />
            {t('reply.restore')}
          </button>
        )}
        <span className="ml-auto tabular-nums">
          {value.length} / {REPLY_MAX}
        </span>
      </div>
    </div>
  )
}
