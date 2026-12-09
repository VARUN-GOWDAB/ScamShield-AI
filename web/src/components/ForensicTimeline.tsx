import { useCallback } from 'react'
import { Activity, CircleAlert, FileCheck, Fingerprint, ShieldCheck } from 'lucide-react'
import { Empty, ErrorState, Loading, Panel } from './common'
import { useResource } from '../hooks/useResource'
import { api } from '../services/api'
import { formatDate, label } from '../utils/display'

export function ForensicTimeline({ caseId, revision = 0 }: { caseId: string; revision?: number }) {
  const load = useCallback((signal: AbortSignal) => api.events(caseId, signal), [caseId])
  return <TimelineView key={revision} load={load} />
}

function TimelineView({ load }: { load: Parameters<typeof useResource<Awaited<ReturnType<typeof api.events>>>>[0] }) {
  const { data, loading, error, refresh } = useResource(load)
  return <Panel title="Forensic event history" description="Recorded events in chronological order.">
    {loading && <Loading />}
    <ErrorState error={error} retry={refresh} />
    {data && (data.length ? <ol className="timeline">{data.map(event => {
      const alert = /FAILED|UNAVAILABLE/.test(event.event_type)
      const Icon = alert ? CircleAlert : event.event_type.startsWith('REPORT') ? FileCheck
        : event.event_type.startsWith('INTEGRITY') ? Fingerprint : event.event_type.startsWith('EVIDENCE') ? ShieldCheck : Activity
      return <li key={event.event_id}>
        <span className={'timeline-icon ' + (alert ? 'event-alert' : '')}><Icon size={17} /></span>
        <div><header><h3>{label(event.event_type)}</h3><time dateTime={event.event_timestamp}>{formatDate(event.event_timestamp)}</time></header>
          <p>{event.details}</p></div>
      </li>
    })}</ol> : <Empty title="No forensic events" description="The backend has no recorded events for this case." />)}
  </Panel>
}
