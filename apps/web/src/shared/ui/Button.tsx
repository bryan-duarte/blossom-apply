import type { ButtonHTMLAttributes } from 'react'

type Variant = 'primary' | 'secondary' | 'quiet'

const VARIANTS: Record<Variant, string> = {
  primary: 'bg-terracotta text-navy hover:bg-terracotta/90 active:bg-terracotta',
  secondary: 'border border-navy/20 bg-white text-navy hover:border-navy/40',
  quiet: 'text-navy/70 hover:bg-navy/5 hover:text-navy',
}

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; pending?: boolean }

export function Button({
  variant = 'secondary',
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
      className={`press inline-flex min-h-10 items-center justify-center rounded-md px-4 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-navy disabled:cursor-not-allowed disabled:opacity-50 ${VARIANTS[variant]} ${className}`}
    />
  )
}
