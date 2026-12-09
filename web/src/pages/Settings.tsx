import { Activity, Database, FileCheck2, HardDrive, RefreshCw, Settings2 } from 'lucide-react'
import { Badge, ErrorState, Loading, PageHeader, Panel } from '../components/common'
import { useSystem } from '../hooks/useSystem'
import { label } from '../utils/display'
import { version } from '../../package.json'

export default function Settings() {
  const { health, readiness } = useSystem()
  const data = readiness.data
  const checks = [
    { title: 'Backend connection', icon: Activity, status: health.data?.status, error: health.error, ready: 'Online' },
    { title: 'Database', icon: Database, status: data?.database, ready: 'Ready' },
    { title: 'Evidence storage', icon: HardDrive, status: data?.evidence_storage, ready: 'Ready' },
    { title: 'Report storage', icon: FileCheck2, status: data?.report_storage, ready: 'Ready' },
  ]

  return <div className="page-stack">
    <PageHeader title="Settings" description="Check the API connection, storage readiness, and provider configuration.">
      <button className="button" onClick={() => { health.refresh(); readiness.refresh() }} disabled={health.loading || readiness.loading}>
        <RefreshCw size={16} />Refresh status
      </button>
    </PageHeader>
    <ErrorState error={health.error} retry={health.refresh} />
    <ErrorState error={readiness.error} retry={readiness.refresh} />
    <Panel title="System status" description="Liveness and readiness checks from the backend." action={<Badge value={data?.status}>{data ? undefined : readiness.loading ? 'Checking…' : 'Unavailable'}</Badge>}>
      <div className="system-grid">{checks.map(check => <article key={check.title}>
        <span className="activity-icon"><check.icon size={19} /></span><h3>{check.title}</h3>
        <Badge value={check.error ? 'unavailable' : check.status}>{check.error ? 'Offline' : check.status === 'ok' ? check.ready : check.status ? label(check.status) : 'Unknown'}</Badge>
      </article>)}</div>
      {data && Object.keys(data.issues).length > 0 && <div className="notice notice-warning"><Settings2 size={19} /><div>
        <strong>Readiness issues</strong><ul>{Object.entries(data.issues).map(([key, message]) => <li key={key}>{label(key)} · {message}</li>)}</ul>
      </div></div>}
    </Panel>
    <Panel title="Analysis provider">
      {readiness.loading && <Loading count={2} />}
      {data && <dl className="metadata">
        <div><dt>Provider</dt><dd>{label(data.provider)}</dd></div>
        <div><dt>Configuration</dt><dd><Badge value={data.provider_configuration}>{data.provider_configuration === 'ok' ? 'Configured' : undefined}</Badge></dd></div>
        <div><dt>External provider connectivity</dt><dd>{label(data.external_provider)}</dd></div>
      </dl>}
      {data?.provider === 'mock' && <p className="muted">Mock mode preserves evidence and returns an inconclusive result without assessing the content.</p>}
      {data?.external_provider === 'not_checked' && <p className="muted">Readiness checks local configuration. Provider connectivity is assessed when analysis runs.</p>}
    </Panel>
    <Panel title="Application">
      <dl className="metadata metadata-two">
        <div><dt>Web application version</dt><dd>{version}</dd></div>
        <div><dt>Web build mode</dt><dd>{import.meta.env.DEV ? 'Development' : 'Production'}</dd></div>
      </dl>
    </Panel>
  </div>
}
