import { useState } from 'react'
import { Controller, useForm, useWatch } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { ArrowRight, ClipboardPenLine, FileText, Fingerprint, ShieldCheck } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { Busy, ErrorState, PageHeader, Panel } from '../components/common'
import { investigationPath } from '../components/CaseTable'
import { confirmCurrentProvider, PrivacyDisclosure } from '../components/Privacy'
import { useSystem } from '../hooks/useSystem'
import { useToast } from '../hooks/useToast'
import { api, ApiError, isExternal, type Provider } from '../services/api'
import { evidenceTypes, type EvidenceType } from '../types/api'
import { evidenceInfo } from '../utils/display'

const maxContent = 20_000
const length = (value: string) => Array.from(value).length
const formSchema = z.object({
  evidence_type: z.enum(evidenceTypes),
  content: z.string().refine(value => !!value.trim(), 'Enter the evidence text.')
    .refine(value => length(value) <= maxContent, 'Evidence may contain up to 20,000 characters.'),
})
type FormValues = z.infer<typeof formSchema>
const samples: Record<EvidenceType, string> = {
  EMAIL: 'Subject: Fictional delivery notice\n\nYour parcel has been paused. Pay a $2 redelivery fee today at https://parcel-demo.example/release. This is sample evidence.',
  SMS: 'Fictional bank alert: we placed a hold on your account. Review the sign-in at https://bank-demo.example/verify. Reply with your code. This is sample evidence.',
  ADVERTISEMENT: 'Fictional promotion: earn $900 a day from home. Pay an application deposit at https://jobs-demo.example/apply. Offer expires tonight. This is sample evidence.',
}

export default function NewInvestigation() {
  const { readiness } = useSystem()
  const notify = useToast()
  const navigate = useNavigate()
  const [error, setError] = useState<unknown>()
  const [consent, setConsent] = useState<{ provider?: Provider; content: string; type: EvidenceType }>()
  const { control, register, handleSubmit, setValue, formState: { errors, isSubmitting } } = useForm<FormValues>({
    resolver: zodResolver(formSchema), defaultValues: { evidence_type: 'EMAIL', content: '' },
  })
  const type = useWatch({ control, name: 'evidence_type' })
  const content = useWatch({ control, name: 'content' })
  const provider = readiness.data?.provider
  const checked = !!consent && consent.provider === provider && consent.content === content && consent.type === type
  const count = length(content)
  const preserved = error instanceof ApiError ? error.caseId : undefined
  const updateDraft = (value: string) => {
    setConsent(undefined)
    setError(undefined)
    setValue('content', value, { shouldTouch: true, shouldValidate: value !== '' })
  }

  async function submit(values: FormValues) {
    setError(undefined)
    try {
      const acknowledge = await confirmCurrentProvider(provider, checked)
      const result = await api.analyze({ ...values, acknowledge_external_ai: acknowledge })
      notify(result.message)
      navigate(investigationPath(result.case_id))
    } catch (failure) {
      setError(failure)
      if (failure instanceof ApiError && (failure.code === 'PROVIDER_CHANGED' || failure.status === 403 || failure.status === 503)) {
        readiness.refresh()
      }
    } finally {
      setConsent(undefined)
    }
  }

  return <div className="page-stack">
    <PageHeader title="Start New Investigation" description="Submit suspicious digital content for analysis and evidence preservation." />
    <div className="submission-layout">
      <form className="page-stack" onSubmit={handleSubmit(submit)} noValidate>
        <fieldset className="panel form-panel" disabled={isSubmitting}>
          <legend className="sr-only">Evidence type</legend>
          <h2>Evidence type</h2><p className="panel-description">Choose the kind of communication you want to preserve.</p>
          <Controller control={control} name="evidence_type" render={({ field }) => <div className="type-grid">
            {evidenceTypes.map((value, index) => {
              const item = evidenceInfo[value]
              return <label key={value} className={'type-option ' + (field.value === value ? 'selected' : '')}>
                <input type="radio" name={field.name} value={value} checked={field.value === value}
                  ref={index === 0 ? field.ref : undefined}
                  onChange={() => { field.onChange(value); setConsent(undefined) }} onBlur={field.onBlur} />
                <item.icon size={21} /><strong>{item.name}</strong><small>{item.description}</small>
              </label>
            })}
          </div>} />
        </fieldset>
        <fieldset className="panel form-panel" disabled={isSubmitting}>
          <legend className="sr-only">Evidence content</legend>
          <div className="editor-heading">
            <div><h2><label htmlFor="evidence-content">Evidence content</label></h2><p className="panel-description">Paste the original communication as received.</p></div>
            <div className="row-actions">
              <button type="button" className="button button-small" onClick={() => updateDraft(samples[type])}><ClipboardPenLine size={15} />Use sample input</button>
              <button type="button" className="button button-small button-ghost" disabled={!content} onClick={() => updateDraft('')}>Clear input</button>
            </div>
          </div>
          <textarea id="evidence-content" {...register('content', { onChange: () => setConsent(undefined) })} rows={10}
            maxLength={maxContent * 2} spellCheck={false} autoComplete="off" placeholder="Paste the original email, message, or advertisement here…"
            aria-invalid={!!errors.content || count > maxContent} aria-describedby={errors.content ? 'content-count content-error' : 'content-count'} />
          <div className="editor-footer"><p className="field-error" id="content-error">{errors.content?.message}</p>
            <p id="content-count" className={count > maxContent ? 'field-error' : 'muted'}>{count.toLocaleString()} / 20,000 characters</p></div>
        </fieldset>
        <fieldset className="submit-options" disabled={isSubmitting}>
          <legend className="sr-only">Analysis consent and submission</legend>
          <PrivacyDisclosure provider={provider} checked={checked} onChange={value => setConsent(value ? { provider, content, type } : undefined)} />
          <ErrorState error={error}>{preserved && <Link className="button button-small" to={investigationPath(preserved)}>Open preserved case <ArrowRight size={15} /></Link>}</ErrorState>
          {readiness.error !== undefined && <ErrorState error={readiness.error} retry={readiness.refresh} />}
          {readiness.data?.status === 'not_ready' && <div className="notice notice-warning" role="status">
            <div><strong>The backend is not ready for analysis.</strong><div className="notice-actions">
              <button className="button button-small" type="button" onClick={readiness.refresh}>Recheck readiness</button>
              <Link className="button button-small" to="/workspace/settings">View system status</Link>
            </div></div>
          </div>}
          <div className="submit-row">
            <button type="submit" className="button button-primary" disabled={readiness.data?.status !== 'ok' || (isExternal(provider) && !checked) || !!preserved || count > maxContent}>
              {isSubmitting ? <Busy>Preserving and analyzing…</Busy> : <><ShieldCheck size={18} />Preserve &amp; Analyze Evidence</>}
            </button>
          </div>
        </fieldset>
      </form>
      <Panel title="Evidence handling" className="submission-aside">
        <div className="handling-item"><FileText size={19} /><div><strong>Original content</strong><p>The API preserves the submitted text and records its collection time.</p></div></div>
        <div className="handling-item"><Fingerprint size={19} /><div><strong>SHA-256 baseline</strong><p>Verify preserved evidence against its recorded digest from the Evidence Vault.</p></div></div>
        <div className="handling-item"><ShieldCheck size={19} /><div><strong>Advisory analysis</strong><p>Review the indicators and their source quotes before drawing conclusions.</p></div></div>
      </Panel>
    </div>
  </div>
}
