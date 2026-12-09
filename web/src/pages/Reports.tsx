import { useCallback, useState } from 'react'
import { Download, FilePlus2, Files, Search } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { investigationPath } from '../components/CaseTable'
import { Busy, Empty, ErrorState, Hash, Loading, PageHeader, Panel } from '../components/common'
import { useResource } from '../hooks/useResource'
import { useToast } from '../hooks/useToast'
import { api } from '../services/api'
import type { Report } from '../types/api'
import { evidenceInfo, formatDate, shortId } from '../utils/display'

function CaseReports({ caseId }: { caseId: string }) {
  const load = useCallback((signal: AbortSignal) => api.reports(caseId, signal), [caseId])
  const reports = useResource(load)
  const notify = useToast()
  const [generating, setGenerating] = useState(false)
  const [downloading, setDownloading] = useState<string>()
  const [error, setError] = useState<unknown>()

  async function generate() {
    setError(undefined)
    setGenerating(true)
    try {
      await api.generateReport(caseId)
      reports.refresh()
      notify('Forensic PDF generated and stored.')
    } catch (failure) {
      setError(failure)
    } finally {
      setGenerating(false)
    }
  }

  async function download(report: Report) {
    setError(undefined)
    setDownloading(report.report_id)
    try {
      await api.download(report)
      notify('Verified PDF download started.')
    } catch (failure) {
      setError(failure)
    } finally {
      setDownloading(undefined)
    }
  }

  return <Panel title="Stored reports" description="The backend checks each stored PDF against its digest before download."
    action={<button className="button button-primary" onClick={() => void generate()} disabled={generating || reports.loading || !reports.data}>
      {generating ? <Busy>Generating…</Busy> : <><FilePlus2 size={17} />Generate PDF report</>}
    </button>}>
    <ErrorState error={error} />
    {reports.loading && <Loading />}
    <ErrorState error={reports.error} retry={reports.refresh} />
    {reports.data && (reports.data.length ? <ul className="report-list">{reports.data.map(report => <li key={report.report_id}>
      <div className="report-top">
        <span className="activity-icon"><Files size={19} /></span>
        <div><h3 className="mono">{report.report_id}</h3><p className="muted">Generated {formatDate(report.generated_at)}</p></div>
        <button className="button button-small" onClick={() => void download(report)} disabled={!!downloading}>
          {downloading === report.report_id ? <Busy>Downloading…</Busy> : <><Download size={16} />Download PDF</>}
        </button>
      </div>
      <p className="muted hash-title">Report SHA-256</p><Hash value={report.content_sha256} />
    </li>)}</ul> : <Empty title="No reports for this investigation" description="Generate a forensic PDF when you’re ready to export this case." />)}
  </Panel>
}

export default function Reports() {
  const [params, setParams] = useSearchParams()
  const selected = params.get('case') || ''
  const [search, setSearch] = useState('')
  const cases = useResource(api.allCases)
  const matching = cases.data?.filter(record => record.case_id === selected || record.case_id.toLowerCase().includes(search.trim().toLowerCase())) || []

  return <div className="page-stack">
    <PageHeader title="Forensic Reports" description="Generate and download verified forensic PDFs for preserved investigations." />
    <Panel title="Select an investigation">
      {cases.loading && <Loading count={1} />}
      <ErrorState error={cases.error} retry={cases.refresh} />
      {cases.data && (cases.data.length ? <>
        <div className="filters report-filters">
          <label className="search-field"><Search size={17} /><span className="sr-only">Filter cases by ID</span>
            <input value={search} onChange={event => setSearch(event.target.value)} placeholder="Filter cases by ID" />
          </label>
          <label><span className="sr-only">Select an investigation</span><select value={selected} onChange={event => setParams(event.target.value ? { case: event.target.value } : {})}>
            <option value="">Choose an investigation</option>
            {selected && !matching.some(record => record.case_id === selected) && <option value={selected}>{selected}</option>}
            {matching.map(record => <option key={record.case_id} value={record.case_id}>{shortId(record.case_id)} · {evidenceInfo[record.evidence_type].name} · {formatDate(record.created_at)}</option>)}
          </select></label>
          {selected && <Link className="button" to={investigationPath(selected)}>Open case</Link>}
        </div>
        {!matching.length && search && <p className="muted">No case IDs match your search.</p>}
      </> : <Empty title="No investigations yet" description="Create an investigation before generating a forensic report.">
        <Link className="button button-small" to="/workspace/new">Start investigation</Link>
      </Empty>)}
    </Panel>
    {selected && <CaseReports key={selected} caseId={selected} />}
  </div>
}
