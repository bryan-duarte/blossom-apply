import { execFileSync } from 'node:child_process'
import { REPOSITORY_ROOT } from './support/env'

// The stack keeps running after the tests: developers run them against their own stack.
export default function globalSetup(): void {
  const run = (args: string[]) =>
    execFileSync('docker', ['compose', ...args], { cwd: REPOSITORY_ROOT, stdio: 'inherit' })
  run(['up', '-d', '--wait'])
  run(['run', '--rm', '--build', '--no-deps', 'migrate', 'python', 'scripts/seed_e2e.py'])
}
