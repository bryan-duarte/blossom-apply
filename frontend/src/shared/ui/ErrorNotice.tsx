import { errorMessage } from '../api/http'

export function ErrorNotice({ error }: { error: unknown }) {
  return (
    <p role="alert" className="rounded-md bg-error/10 px-3 py-2 text-sm text-error">
      {errorMessage(error)}
    </p>
  )
}
