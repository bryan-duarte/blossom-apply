import { createFileRoute } from '@tanstack/react-router'
import { Queue } from '../case-review/Queue'

export const Route = createFileRoute('/luis/')({
  component: Queue,
})
