import type { ButtonHTMLAttributes } from 'react'

// inverse and outlineInverse sit on the Navy panel.
type Variant = 'primary' | 'accent' | 'secondary' | 'quiet' | 'inverse' | 'outlineInverse'
type Size = 'md' | 'sm'

const VARIANTS: Record<Variant, string> = {
  primary: 'bg-navy text-white hover:bg-navy/90',
  accent: 'bg-terracotta font-bold text-white hover:bg-terracotta/90',
  secondary: 'border border-navy text-navy hover:bg-navy/5',
  quiet: 'text-navy hover:bg-navy/5',
  inverse: 'bg-white text-navy hover:bg-white/90',
  outlineInverse: 'border border-white/70 text-white hover:bg-white/10',
}

const SIZES: Record<Size, string> = {
  md: 'min-h-11 px-6 text-base',
  sm: 'min-h-9 px-4 text-sm',
}

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant
  size?: Size
  pending?: boolean
}

export function Button({
  variant = 'secondary',
  size = 'md',
  pending = false,
  className = '',
  ...props
}: Props) {
  return (
    <button
      type="button"
      {...props}
      disabled={props.disabled || pending}
      aria-busy={pending || undefined}
      className={`press inline-flex items-center justify-center gap-2 rounded-full font-medium whitespace-nowrap focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-navy disabled:cursor-not-allowed disabled:opacity-45 ${SIZES[size]} ${VARIANTS[variant]} ${className}`}
    />
  )
}
