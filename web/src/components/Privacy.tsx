import { Info, LockKeyhole } from 'lucide-react'
import { ApiError, api, isExternal, type Provider } from '../services/api'
import { label } from '../utils/display'

export async function confirmCurrentProvider(displayed: Provider | undefined, consent: boolean) {
  const current = await api.readiness()
  if (current.provider !== displayed) {
    throw new ApiError('The provider changed. Review the updated disclosure before submitting again.', 409, 'PROVIDER_CHANGED')
  }
  if (current.status !== 'ok') throw new ApiError('The backend is not ready for analysis. Check System Settings and try again.', 503)
  if (isExternal(current.provider) && !consent) throw new ApiError('Acknowledge external sharing before starting analysis.', 403)
  return isExternal(current.provider) && consent
}

export function PrivacyDisclosure({ provider, checked, onChange }: {
  provider?: Provider; checked: boolean; onChange: (value: boolean) => void
}) {
  if (isExternal(provider)) {
    return <div className="notice notice-warning">
      <LockKeyhole size={19} />
      <div>
        <strong>External AI sharing · {label(provider)}</strong>
        <p>The full evidence text, evidence type, selected model, analysis instructions, and output schema will be sent to {label(provider)} for analysis.</p>
        <label className="check-row">
          <input type="checkbox" checked={checked} onChange={event => onChange(event.target.checked)} />
          I acknowledge that this evidence will be sent to {label(provider)} for analysis.
        </label>
      </div>
    </div>
  }
  return <div className="notice"><Info size={19} /><div>
    <strong>{provider === 'mock' ? 'Mock analysis mode' : 'Provider status'}</strong>
    <p>{provider === 'mock' ? 'Evidence is preserved locally. Mock results are inconclusive and do not assess the submitted content.' : 'A ready analysis provider is required before evidence can be submitted.'}</p>
  </div></div>
}
