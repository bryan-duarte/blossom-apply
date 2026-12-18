import { existsSync, readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

export const REPOSITORY_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../../..')
export const WEB_URL = process.env.E2E_BASE_URL ?? 'http://localhost:5173'
export const API_URL = process.env.E2E_API_URL ?? 'http://localhost:8000'

// The e2e cases that seed_e2e.py resets before each run.
export const E2E_HAPPY = 'e2e00000-0000-4000-8000-000000000001'
export const E2E_STALE = 'e2e00000-0000-4000-8000-000000000002'

export function dotenvValue(name: string): string | undefined {
  const dotenv = resolve(REPOSITORY_ROOT, '.env')
  if (!existsSync(dotenv)) return undefined
  const line = readFileSync(dotenv, 'utf8')
    .split('\n')
    .find((entry) => entry.startsWith(`${name}=`))
  return line?.slice(name.length + 1).trim()
}

// The shared demo sign-in of the local stack, from the environment or the .env of the repo.
export function demoSignIn(): { email: string; password: string } {
  const email = process.env.DEMO_EMAIL ?? dotenvValue('DEMO_EMAIL')
  const password = process.env.DEMO_PASSWORD ?? dotenvValue('DEMO_PASSWORD')
  if (!email || !password) throw new Error('Set DEMO_EMAIL and DEMO_PASSWORD in .env')
  return { email, password }
}
