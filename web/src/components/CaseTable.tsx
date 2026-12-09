import { ArrowUpRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { CaseRecord } from '../types/api'
import { evidenceInfo, formatDate, label, shortId } from '../utils/display'
import { Badge } from './common'

export const investigationPath = (id: string) => '/workspace/investigations/' + encodeURIComponent(id)
export const integrityPath = (id: string) => '/workspace/evidence/' + encodeURIComponent(id) + '/integrity'
export const reportsPath = (id: string) => '/workspace/reports?case=' + encodeURIComponent(id)

export function EvidenceLabel({ type }: { type: CaseRecord['evidence_type'] }) {
  const { icon: Icon, name } = evidenceInfo[type]
  return <span className="evidence-label"><Icon size={16} />{name}</span>
}

export function CaseTable({ cases, compact = false }: { cases: CaseRecord[]; compact?: boolean }) {
  return <div className="table-scroll" tabIndex={0} role="region" aria-label="Investigation records">
    <table className="data-table">
      <thead><tr><th scope="col">Case ID</th><th scope="col">Evidence Type</th><th scope="col">Created At</th>
        <th scope="col">Risk Level</th><th scope="col">Status</th>{!compact && <th scope="col">AI Provider</th>}<th scope="col">Action</th></tr></thead>
      <tbody>{cases.map(record => <tr key={record.case_id}>
        <td><Link className="mono case-link" title={record.case_id} to={investigationPath(record.case_id)}>{shortId(record.case_id)}</Link></td>
        <td><EvidenceLabel type={record.evidence_type} /></td>
        <td className="muted date-cell">{formatDate(record.created_at)}</td>
        <td><Badge value={record.risk_level}>{record.risk_level ? undefined : 'Unassessed'}</Badge></td>
        <td><Badge value={record.analysis_status} /></td>
        {!compact && <td>{label(record.analysis_provider)}</td>}
        <td><Link className="icon-button" to={investigationPath(record.case_id)} title="View investigation" aria-label={'View investigation ' + record.case_id}><ArrowUpRight size={17} /></Link></td>
      </tr>)}</tbody>
    </table>
  </div>
}
