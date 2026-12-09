import { useCallback, useState } from 'react'
import { ArrowLeft, ArrowRight, Fingerprint, RefreshCw, Search } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { CaseTable, EvidenceLabel, integrityPath, investigationPath } from '../components/CaseTable'
import { Badge, Empty, ErrorState, Hash, Loading, PageHeader, Panel } from '../components/common'
import { useResource } from '../hooks/useResource'
import { api } from '../services/api'
import { analysisStatuses, evidenceTypes, riskLevels, type CaseRecord } from '../types/api'
import { evidenceInfo, formatDate, integrityFromEvents, label, shortId } from '../utils/display'

const size = 12

function VaultTable({ cases }: { cases: CaseRecord[] }) {
  const loadStatuses = useCallback(async (signal: AbortSignal) => {
    const results = await Promise.allSettled(cases.map(record => api.events(record.case_id, signal)))
    return results.map(result => result.status === 'fulfilled' ? integrityFromEvents(result.value) : 'lookup_error')
  }, [cases])
  const statuses = useResource(loadStatuses)
  return <>
    <div className="table-scroll" tabIndex={0} role="region" aria-label="Evidence records">
      <table className="data-table vault-table">
        <thead><tr><th scope="col">Evidence ID</th><th scope="col">Evidence type</th><th scope="col">SHA-256 fingerprint</th><th scope="col">Collected at</th>
          <th scope="col">Analysis</th><th scope="col">Integrity</th><th scope="col">Actions</th></tr></thead>
        <tbody>{cases.map((record, index) => {
          const status = statuses.data?.[index]
          return <tr key={record.case_id}>
            <td><Link className="mono case-link" title={record.case_id} to={investigationPath(record.case_id) + '#original-evidence'}>{shortId(record.case_id)}</Link></td>
            <td><EvidenceLabel type={record.evidence_type} /></td>
            <td><Hash value={record.evidence_sha256} /></td>
            <td className="muted date-cell">{formatDate(record.evidence_collected_at)}</td>
            <td><Badge value={record.analysis_status} /></td>
            <td><Badge value={status}>{statuses.loading ? 'Checking…' : status === 'lookup_error' ? 'Lookup failed' : status ? undefined : 'Not checked'}</Badge></td>
            <td><Link className="button button-small" to={integrityPath(record.case_id)}><Fingerprint size={15} />Verify</Link></td>
          </tr>
        })}</tbody>
      </table>
    </div>
    {statuses.data?.includes('lookup_error') && <div className="pagination">
      <span>Some integrity histories could not be loaded.</span><button className="button button-small" onClick={statuses.refresh}>Retry status lookup</button>
    </div>}
  </>
}

export default function Records({ vault = false }: { vault?: boolean }) {
  const [params] = useSearchParams()
  const [query, setQuery] = useState('')
  const [type, setType] = useState('')
  const [risk, setRisk] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(0)
  const search = query.trim().toLowerCase()
  const filtered = !!(search || type || risk || status)
  const loadPage = useCallback(async (signal: AbortSignal) => {
    if (!filtered) {
      const items = await api.cases(size + 1, page * size, signal)
      return { cases: items.slice(0, size), next: items.length > size }
    }
    const items = await api.allCases(signal)
    const matching = items.filter(record =>
      (!search || record.case_id.toLowerCase().includes(search)) &&
      (!type || record.evidence_type === type) &&
      (!risk || (record.risk_level || 'UNASSESSED') === risk) &&
      (!status || record.analysis_status === status),
    )
    return { cases: matching.slice(page * size, (page + 1) * size), next: matching.length > (page + 1) * size, total: matching.length }
  }, [filtered, page, risk, search, status, type])
  const records = useResource(loadPage)
  const cases = records.data?.cases ?? []
  const verifyMode = vault && params.get('mode') === 'verify'

  function updateFilter(setter: (value: string) => void, value: string) {
    setter(value)
    setPage(0)
  }

  return <div className="page-stack">
    <PageHeader title={vault ? 'Evidence Vault' : 'Investigations'}
      description={vault ? 'Browse original evidence, SHA-256 fingerprints, and recorded integrity checks.' : 'Search and review the investigations preserved by ScamShield AI.'}>
      <button className="button" onClick={records.refresh} disabled={records.loading}><RefreshCw size={16} />Refresh records</button>
    </PageHeader>
    {verifyMode && <div className="notice"><Fingerprint size={19} /><div><strong>Select evidence to verify</strong><p>Choose Verify on a record to open its integrity check.</p></div></div>}
    <Panel title={vault ? 'Preserved evidence' : 'Investigation history'} description={vault ? 'The case ID identifies each evidence record.' : 'Cases are listed newest first.'}>
      <div className="filters">
        <label className="search-field"><Search size={17} /><span className="sr-only">Search by case ID</span>
          <input value={query} onChange={event => updateFilter(setQuery, event.target.value)} placeholder="Search by case ID" />
        </label>
        <label><span className="sr-only">Evidence type</span><select value={type} onChange={event => updateFilter(setType, event.target.value)}>
          <option value="">All evidence types</option>{evidenceTypes.map(option => <option key={option} value={option}>{evidenceInfo[option].name}</option>)}</select></label>
        {!vault && <>
          <label><span className="sr-only">Risk level</span><select value={risk} onChange={event => updateFilter(setRisk, event.target.value)}>
            <option value="">All risk levels</option>{[...riskLevels, 'UNASSESSED'].map(option => <option key={option} value={option}>{label(option)}</option>)}</select></label>
          <label><span className="sr-only">Analysis status</span><select value={status} onChange={event => updateFilter(setStatus, event.target.value)}>
            <option value="">All statuses</option>{analysisStatuses.map(option => <option key={option} value={option}>{label(option)}</option>)}</select></label>
        </>}
      </div>
      {records.loading && <Loading />}
      <ErrorState error={records.error} retry={records.refresh} />
      {records.data && (cases.length ? (vault ? <VaultTable cases={cases} /> : <CaseTable cases={cases} />) :
        <Empty title={filtered ? 'No matching records' : vault ? 'The evidence vault is empty' : 'No investigations yet'}
          description={filtered ? 'Try a different case ID or adjust the filters.' : 'Evidence will appear here when you create an investigation.'}>
          {!filtered && page === 0 && <Link className="button button-small" to="/workspace/new">Start investigation</Link>}
        </Empty>)}
      <div className="pagination">
        <p aria-live="polite">{cases.length ? `Showing ${page * size + 1}–${page * size + cases.length}${records.data?.total === undefined ? '' : ' of ' + records.data.total}` : `Page ${page + 1}`}</p>
        <div><button className="button button-small" onClick={() => setPage(value => value - 1)} disabled={page === 0}><ArrowLeft size={15} />Previous</button>
          <button className="button button-small" onClick={() => setPage(value => value + 1)} disabled={!records.data?.next}>Next<ArrowRight size={15} /></button></div>
      </div>
    </Panel>
  </div>
}
