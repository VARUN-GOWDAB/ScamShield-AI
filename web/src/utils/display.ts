import { Megaphone, Mail, MessagesSquare } from 'lucide-react'
import type { EvidenceType, ForensicEvent } from '../types/api'

export const evidenceInfo = {
  EMAIL: { name: 'Email', icon: Mail, description: 'Suspicious emails and replies' },
  SMS: { name: 'SMS', icon: MessagesSquare, description: 'Text messages and alerts' },
  ADVERTISEMENT: { name: 'Advertisement', icon: Megaphone, description: 'Online offers and promotions' },
} satisfies Record<EvidenceType, { name: string; icon: typeof Mail; description: string }>

const labels: Record<string, string> = {
  ANALYSIS_COMPLETED: 'Completed',
  ANALYSIS_FAILED: 'Failed',
  AI_ANALYSIS_FAILED: 'AI analysis failed',
  AI_ANALYSIS_COMPLETED: 'AI analysis completed',
  PENDING_AI_ANALYSIS: 'Pending',
  unconfigured: 'Unconfigured',
  openai: 'OpenAI',
  openrouter: 'OpenRouter',
  mock: 'Mock',
  ok: 'Ready',
  not_ready: 'Not ready',
  not_checked: 'Not checked',
  not_required: 'Not required',
  VERIFIED: 'Verified',
  FAILED: 'Failed',
  UNAVAILABLE: 'Unavailable',
}

export function label(value?: string | null) {
  if (!value) return 'Not recorded'
  return labels[value] || value.toLowerCase().replaceAll('_', ' ').replace(/^./, c => c.toUpperCase())
}

export function formatDate(value?: string | null) {
  if (!value) return 'Not recorded'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium', timeStyle: 'short', timeZone: 'UTC',
  }).format(date) + ' UTC'
}

export function shortId(id: string) {
  return id.length > 17 ? id.slice(0, 10) + '…' + id.slice(-5) : id
}

export function integrityFromEvents(events: ForensicEvent[]) {
  const latest = events.slice().reverse().find(event => ['INTEGRITY_VERIFIED', 'INTEGRITY_FAILED', 'INTEGRITY_UNAVAILABLE'].includes(event.event_type))
  return latest?.event_type.replace('INTEGRITY_', '')
}
