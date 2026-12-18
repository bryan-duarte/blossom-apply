type Step = { key: string; label: string }

type Props = { steps: Step[]; current: string }

export function StatusSteps({ steps, current }: Props) {
  const currentIndex = steps.findIndex((step) => step.key === current)
  return (
    <ol className="space-y-2" aria-label="Status">
      {steps.map((step, index) => {
        const reached = index <= currentIndex
        return (
          <li
            key={step.key}
            aria-current={index === currentIndex ? 'step' : undefined}
            className="flex items-center gap-3 text-sm"
          >
            <span
              aria-hidden
              className={`size-2.5 rounded-full transition-colors duration-300 ${
                reached ? 'bg-success' : 'border border-navy/30 bg-white'
              }`}
            />
            <span className={reached ? 'text-navy' : 'text-navy/50'}>{step.label}</span>
          </li>
        )
      })}
    </ol>
  )
}
