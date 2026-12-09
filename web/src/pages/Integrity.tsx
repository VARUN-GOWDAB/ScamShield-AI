import { useCallback, useState } from 'react'
import { ArrowLeft, Fingerprint, ShieldCheck } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { investigationPath } from '../components/CaseTable'
import { Badge, Busy, ErrorState, Hash, Loading, PageHeader, Panel } from '../components/common'
import { ForensicTimeline } from '../components/ForensicTimeline'
import { useResource } from '../hooks/useResource'
import { useToast } from '../hooks/useToast'
import { api } from '../services/api'
import type { IntegrityResult } from '../types/api'
import { evidenceInfo, formatDate } from '../utils/display'

function DigestDifference({ original, calculated }: { original: string; calculated: string }) {
  return <code className="digest-difference" aria-label={calculated}>{Array.from(calculated).map((char, index) =>
    char.toLowerCase() === original[index]?.toLowerCase()
      ? <span key={index}>{char}</span>
      : <mark key={index}>{char}</mark>,
  )}</code>
}

export default function Integrity() {
  const { caseId = '' } = useParams()
  const load = useCallback((signal: AbortSignal) => api.case(caseId, signal), [caseId])
  const record = useResource(load)
  const [result, setResult] = useState<IntegrityResult>()
  const [error, setError] = useState<unknown>()
  const [pending, setPending] = useState(false)
  const [revision, setRevision] = useState(0)
  const notify = useToast()

  async function verify() {
    setError(undefined)
    setPending(true)
    try {
      const response = await api.verify(caseId)
      setResult(response)
      setRevision(value => value + 1)
      if (response.integrity_status === 'VERIFIED') notify('Evidence matches its recorded SHA-256 baseline.')
    } catch (failure) {
      setError(failure)
    } finally {
      setPending(false)
    }
  }

  return <div className="page-stack">
    <PageHeader title="Evidence Integrity" description="Check the preserved content against its original SHA-256 digest.">
      <Link className="button" to="/workspace/evidence"><ArrowLeft size={16} />Evidence Vault</Link>
    </PageHeader>
    {record.loading && <Loading />}
    <ErrorState error={record.error} retry={record.refresh} />
    {record.data && <>
      <Panel title="SHA-256 verification" description={record.data.case_id} action={<Badge value={result?.integrity_status}>{result ? undefined : 'Ready to verify'}</Badge>}>
        <dl className="metadata metadata-two">
          <div><dt>Evidence type</dt><dd>{evidenceInfo[record.data.evidence_type].name}</dd></div>
          <div><dt>Evidence collected</dt><dd>{formatDate(result?.evidence_collected_at ?? record.data.evidence_collected_at)}</dd></div>
        </dl>
        <div className="hash-compare">
          <div><h3>Original SHA-256</h3><Hash value={result ? result.original_sha256 : record.data.evidence_sha256} /></div>
          <div><h3>Calculated SHA-256</h3>{result ? <Hash value={result.calculated_sha256} /> : <p className="muted">Run verification to calculate the digest.</p>}</div>
        </div>
        {result?.integrity_status === 'FAILED' && result.original_sha256 && result.calculated_sha256 &&
          <div className="digest-preview"><p>Different characters in the calculated digest are highlighted.</p><DigestDifference original={result.original_sha256} calculated={result.calculated_sha256} /></div>}
        {result && <div className={'notice ' + (result.integrity_status === 'VERIFIED' ? 'notice-success' : result.integrity_status === 'FAILED' ? 'notice-error' : 'notice-warning')} role="status">
          <ShieldCheck size={19} /><div><strong>{result.message}</strong><p>Verified at {formatDate(result.verified_at)}</p></div>
        </div>}
        <ErrorState error={error} />
        <div className="row-actions panel-actions">
          <button className="button button-primary" disabled={pending} onClick={() => void verify()}>{pending ? <Busy>Verifying…</Busy> : <><Fingerprint size={17} />Verify Evidence Integrity</>}</button>
          <Link className="button" to={investigationPath(record.data.case_id) + '#original-evidence'}>Open original evidence</Link>
        </div>
      </Panel>
      <ForensicTimeline caseId={caseId} revision={revision} />
    </>}
  </div>
}
