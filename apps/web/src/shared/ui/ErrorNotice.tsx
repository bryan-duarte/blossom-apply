import { errorMessage } from '../api/http'

export function ErrorNotice({ error }: { error: unknown }) {
  return (
    <p role="alert" className="rounded-xl bg-error/10 px-4 py-3 text-sm text-error">
      {errorMessage(error)}
    </p>
  )
}
