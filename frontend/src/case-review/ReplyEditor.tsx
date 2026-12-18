import { t } from '../shared/i18n/t'

const REPLY_MAX = 1200

type Props = { draft: string; value: string; onChange: (reply: string) => void; readOnly: boolean }

export function ReplyEditor({ draft, value, onChange, readOnly }: Props) {
  const isEdited = value.trim() !== draft.trim()
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <label htmlFor="reply" className="sr-only">
          {t('reply.label')}
        </label>
        {isEdited && <span className="text-xs text-navy/60">{t('reply.edited')}</span>}
      </div>
      <textarea
        id="reply"
        value={value}
        readOnly={readOnly}
        maxLength={REPLY_MAX}
        rows={4}
        onChange={(event) => onChange(event.target.value)}
        className="w-full rounded-md border border-navy/20 px-3 py-2 leading-relaxed focus-visible:outline-2 focus-visible:outline-navy read-only:bg-clay/40"
      />
      {isEdited && !readOnly && (
        <button
          type="button"
          onClick={() => onChange(draft)}
          className="text-xs text-navy/60 underline-offset-4 hover:text-navy hover:underline"
        >
          {t('reply.restore')}
        </button>
      )}
    </div>
  )
}
