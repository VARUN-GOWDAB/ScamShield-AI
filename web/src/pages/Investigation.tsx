import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { ArrowLeft, Files, Fingerprint, Info, RotateCcw, ShieldCheck } from 'lucide-react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { integrityPath, reportsPath } from '../components/CaseTable'
import { Badge, Busy, Dialog, ErrorState, Hash, Loading, PageHeader, Panel } from '../components/common'
import { ForensicTimeline } from '../components/ForensicTimeline'
import { confirmCurrentProvider, PrivacyDisclosure } from '../components/Privacy'
import { useResource } from '../hooks/useResource'
import { useSystem } from '../hooks/useSystem'
import { useToast } from '../hooks/useToast'
import { api, ApiError, isExternal, type Provider } from '../services/api'
import type { AnalysisAttempt, CaseDetail } from '../types/api'
import { evidenceInfo, formatDate, label } from '../utils/display'

function Field({ name, children }: { name: string; children?: ReactNode }) {
  return <div><dt>{name}</dt><dd>{children ?? 'Not recorded'}</dd></div>
}

function AttemptDetails({ attempt }: { attempt: AnalysisAttempt }) {
  return <dl className="metadata">
    <Field name="Attempt ID"><code>{attempt.attempt_id}</code></Field>
    <Field name="Provider">{label(attempt.provider)}</Field>
    <Field name="Configured model">{attempt.configured_model}</Field>
    <Field name="Reported model">{attempt.reported_model}</Field>
    <Field name="Prompt version">{attempt.prompt_version}</Field>
    <Field name="Trigger">{label(attempt.trigger)}</Field>
    <Field name="Started">{formatDate(attempt.started_at)}</Field>
    <Field name="Completed">{formatDate(attempt.completed_at)}</Field>
    <Field name="Duration">{attempt.duration_ms === null ? undefined : `${attempt.duration_ms.toLocaleString()} ms`}</Field>
    <Field name="Execution status"><Badge value={attempt.status} /></Field>
    {attempt.error_code && <Field name="Error code"><code>{attempt.error_code}</code></Field>}
  </dl>
}

function AnalysisList({ title, items }: { title: string; items: string[] | null }) {
  return <section className="analysis-list"><h3>{title}</h3>
    {items?.length ? <ul>{items.map((item, index) => <li key={index}>{item}</li>)}</ul> : <p className="muted">No items recorded.</p>}
  </section>
}

function AnalysisPanel({ record }: { record: CaseDetail }) {
  return <Panel title="Risk assessment" description="An advisory assessment of the preserved communication."
    action={<Badge value={record.risk_level}>{record.risk_level ? undefined : 'Unassessed'}</Badge>}>
    <div className="notice"><Info size={19} /><div>
      <strong>{record.analysis_provider === 'mock' ? 'Mock analysis' : 'Advisory assessment'}</strong>
      <p>{record.analysis_provider === 'mock'
        ? 'Mock results are inconclusive and do not assess the submitted content.'
        : 'Use the preserved evidence and quoted indicators to independently assess the findings. An AI result does not establish fraud.'}</p>
    </div></div>
    <div className="analysis-summary"><h3>{record.scam_type || 'Analysis summary'}</h3><p>{record.summary || 'No advisory summary is recorded for this case.'}</p></div>
    <section className="indicator-list"><h3>Suspicious indicators</h3>
      {record.indicators?.length ? record.indicators.map((indicator, index) => <article key={index}>
        <blockquote>{indicator.evidence_quote}</blockquote><p>{indicator.explanation}</p>
      </article>) : <p className="muted">No indicators recorded.</p>}
    </section>
    <div className="analysis-columns"><AnalysisList title="Recommended actions" items={record.recommended_actions} /><AnalysisList title="Analysis limitations" items={record.limitations} /></div>
  </Panel>
}

function RetryAnalysis({ record, onClose, onFinished }: { record: CaseDetail; onClose: () => void; onFinished: () => void }) {
  const { readiness } = useSystem()
  const notify = useToast()
  const provider = readiness.data?.provider
  const [consent, setConsent] = useState<Provider>()
  const [confirm, setConfirm] = useState(false)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<unknown>()
  const replace = record.analysis_status === 'ANALYSIS_COMPLETED'
  const checked = !!consent && consent === provider
  const canSubmit = readiness.data?.status === 'ok' && (!replace || confirm) && (!isExternal(provider) || checked)

  async function submit() {
    setError(undefined)
    setPending(true)
    try {
      const acknowledge = await confirmCurrentProvider(provider, checked)
      const result = await api.reanalyze(record.case_id, { replace_completed: replace && confirm, acknowledge_external_ai: acknowledge })
      notify(result.message)
      onClose()
      onFinished()
    } catch (failure) {
      setError(failure)
      if (failure instanceof ApiError) {
        if (failure.caseId || failure.status === 409) onFinished()
        if (failure.code === 'PROVIDER_CHANGED' || failure.status === 403 || failure.status === 503) readiness.refresh()
      }
    } finally {
      setPending(false)
      setConsent(undefined)
      setConfirm(false)
    }
  }
  return <Dialog title={replace ? 'Replace completed analysis' : 'Retry analysis'} onClose={onClose} busy={pending}>
    <fieldset className="dialog-fields" disabled={pending}>
      <legend className="sr-only">Analysis confirmation</legend>
      <p>The new attempt uses the original preserved evidence.</p>
      {replace && <label className="check-row replace-check"><input type="checkbox" checked={confirm}
        onChange={event => setConfirm(event.target.checked)} />I confirm that a successful attempt may replace the current completed analysis.</label>}
      <PrivacyDisclosure provider={provider} checked={checked} onChange={value => setConsent(value ? provider : undefined)} />
      <ErrorState error={error} />
      <div className="row-actions dialog-actions">
        <button className="button" onClick={onClose}>Cancel</button>
        <button className="button button-primary" disabled={!canSubmit} onClick={() => void submit()}>
          {pending ? <Busy>Analyzing…</Busy> : replace ? 'Replace analysis' : 'Retry analysis'}
        </button>
      </div>
    </fieldset>
  </Dialog>
}

export default function Investigation() {
  const { caseId = '' } = useParams()
  const { hash } = useLocation()
  const [selected, setSelected] = useState<CaseDetail>()
  const [eventsRevision, setEventsRevision] = useState(0)
  const load = useCallback((signal: AbortSignal) => api.case(caseId, signal), [caseId])
  const { data, loading, error, refresh } = useResource(load)

  useEffect(() => {
    if (data && hash === '#original-evidence') document.getElementById('original-evidence')?.scrollIntoView({ block: 'start' })
  }, [data, hash])

  return <div className="page-stack">
    <PageHeader title="Investigation Report" description={data?.case_id || 'Review the preserved evidence and advisory analysis.'}>
      <Link className="button" to="/workspace/investigations"><ArrowLeft size={15} />Investigations</Link>
    </PageHeader>
    {loading && <Loading />}
    <ErrorState error={error} retry={refresh} />
    {data && <>
      <Panel title="Case record" action={<Badge value={data.analysis_status} />}>
        <dl className="metadata">
          <Field name="Case ID"><code>{data.case_id}</code></Field>
          <Field name="Evidence type">{evidenceInfo[data.evidence_type].name}</Field>
          <Field name="Created at">{formatDate(data.created_at)}</Field>
          <Field name="Evidence collected">{formatDate(data.evidence_collected_at)}</Field>
          <Field name="AI provider">{label(data.analysis_provider)}</Field>
          <Field name="Producing attempt ID">{data.analysis_attempt_id ? <code>{data.analysis_attempt_id}</code> : undefined}</Field>
        </dl>
        <div className="row-actions panel-actions">
          <Link className="button" to={integrityPath(data.case_id)}><Fingerprint size={16} />Verify integrity</Link>
          <Link className="button" to={reportsPath(data.case_id)}><Files size={16} />PDF reports</Link>
          <button className="button" onClick={() => setSelected(data)}><RotateCcw size={16} />
            {data.analysis_status === 'ANALYSIS_COMPLETED' ? 'Replace analysis' : 'Retry analysis'}
          </button>
        </div>
      </Panel>
      <AnalysisPanel record={data} />
      <Panel id="original-evidence" title="Original evidence" description="Read-only preserved content." action={<ShieldCheck className="panel-icon" size={20} />}>
        <pre className="evidence-text" tabIndex={0} aria-label="Original evidence content">{data.original_content}</pre>
        <h3 className="hash-title">Recorded SHA-256</h3><Hash value={data.evidence_sha256} />
      </Panel>
      <Panel title="Analysis provenance" description="Execution metadata for the attempt that produced the current result.">
        {data.analysis_provenance ? <AttemptDetails attempt={data.analysis_provenance} /> : <p className="muted">No producing attempt metadata is available.</p>}
        <div className="attempt-history"><h3>Analysis attempt history</h3>
          {data.analysis_attempts.length ? data.analysis_attempts.map(attempt => <details key={attempt.attempt_id}>
            <summary><span>{label(attempt.trigger)} · {formatDate(attempt.started_at)}</span><Badge value={attempt.status} /></summary>
            <AttemptDetails attempt={attempt} />
          </details>) : <p className="muted">No attempts are recorded.</p>}
        </div>
      </Panel>
      <ForensicTimeline caseId={caseId} revision={eventsRevision} />
    </>}
    {selected && <RetryAnalysis record={selected} onClose={() => setSelected(undefined)}
      onFinished={() => { refresh(); setEventsRevision(value => value + 1) }} />}
  </div>
}
