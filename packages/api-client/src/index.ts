import type { components } from './schema'

export type { components, paths } from './schema'

/** One schema of the API, by its name in openapi.json. */
export type Schema<Name extends keyof components['schemas']> = components['schemas'][Name]
