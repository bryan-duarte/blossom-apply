import { t } from '../shared/i18n/t'
import { Badge } from '../shared/ui/Badge'

const REPLY_MAX = 1200

type Props = { draft: string; value: string; onChange: (reply: string) => void; readOnly: boolean }

export function ReplyEditor({ draft, value, onChange, readOnly }: Props) {
  const isEdited = value.trim() !== draft.trim()
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-2">
        <label htmlFor="reply" className="sr-only">
          {t('reply.label')}
        </label>
        {isEdited && <Badge>{t('reply.edited')}</Badge>}
      </div>
      <textarea
        id="reply"
        value={value}
        readOnly={readOnly}
        maxLength={REPLY_MAX}
        rows={5}
        onChange={(event) => onChange(event.target.value)}
        className="w-full rounded-xl border border-fog bg-white px-4 py-3 text-base leading-relaxed focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy read-only:border-sand read-only:bg-clay/50"
      />
      {isEdited && !readOnly && (
        <button
          type="button"
          onClick={() => onChange(draft)}
          className="min-h-8 text-sm underline underline-offset-4 focus-visible:outline-2 focus-visible:outline-navy"
        >
          {t('reply.restore')}
        </button>
      )}
    </div>
  )
}
