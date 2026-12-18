import { t } from '../shared/i18n/t'
import { dataName } from './labels'

// The guardrail writes hidden data as {TYPE}. Show a plain label in its place.
const HIDDEN_DATA = /\{([A-Z_]+)\}/g

const TAG_TONES = {
  light: 'bg-navy text-white',
  dark: 'bg-white/20 text-white',
}

type Props = { text: string; tone?: keyof typeof TAG_TONES }

export function MaskedText({ text, tone = 'light' }: Props) {
  return text.split(HIDDEN_DATA).map((part, index) =>
    index % 2 === 1 ? (
      <span key={index} className={`rounded-md px-1.5 text-[0.92em] ${TAG_TONES[tone]}`}>
        {t('screen.hiddenData').replace('{item}', dataName(part))}
      </span>
    ) : (
      part
    ),
  )
}
