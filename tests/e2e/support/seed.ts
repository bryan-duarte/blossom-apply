import { execFileSync } from 'node:child_process'
import { REPOSITORY_ROOT } from './env'

// Resets the two e2e cases to "waiting for a decision" (scripts/seed_e2e.py is idempotent).
export function resetE2eCases(build: boolean): void {
  const buildFlag = build ? ['--build'] : []
  execFileSync(
    'docker',
    ['compose', 'run', '--rm', ...buildFlag, '--no-deps', 'migrate', 'python', 'scripts/seed_e2e.py'],
    { cwd: REPOSITORY_ROOT, stdio: 'inherit' },
  )
}
