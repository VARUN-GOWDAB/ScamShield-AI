import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { AlertCircle, Check, Copy, FolderOpen, LoaderCircle, ShieldCheck, X } from 'lucide-react'
import { label } from '../utils/display'

export function Brand({ to = '/', compact = false }: { to?: string; compact?: boolean }) {
  return <Link className={'brand' + (compact ? ' brand-compact' : '')} to={to}>
    <span className="brand-icon"><ShieldCheck size={21} strokeWidth={2.1} /></span>
    <span>ScamShield<span className="brand-ai"> AI</span></span>
  </Link>
}

export function PageHeader({ title, description, children }: { title: string; description: string; children?: ReactNode }) {
  return <header className="page-heading">
    <div><h1>{title}</h1><p>{description}</p></div>
    {children && <div className="heading-actions">{children}</div>}
  </header>
}

export function Panel({ title, description, action, children, className = '', id }: {
  title: string; description?: string; action?: ReactNode; children: ReactNode; className?: string; id?: string
}) {
  return <section id={id} className={'panel ' + className}>
    <header className="panel-heading"><div><h2>{title}</h2>{description && <p>{description}</p>}</div>{action}</header>
    {children}
  </section>
}

const tones: Record<string, string> = {
  HIGH: 'red', MEDIUM: 'amber', LOW: 'green', INCONCLUSIVE: 'neutral',
  ANALYSIS_COMPLETED: 'green', ANALYSIS_FAILED: 'red', PENDING_AI_ANALYSIS: 'amber',
  VERIFIED: 'green', FAILED: 'red', UNAVAILABLE: 'amber', ok: 'green', not_ready: 'amber',
  SUCCEEDED: 'green', RUNNING: 'amber', invalid: 'red', unavailable: 'red',
}
export function Badge({ value, children }: { value?: string | null; children?: ReactNode }) {
  return <span className={'badge badge-' + (tones[value || ''] || 'neutral')}>
    <span className="badge-dot" />{children || label(value)}
  </span>
}

export function Empty({ title, description, children }: { title: string; description: string; children?: ReactNode }) {
  return <div className="empty-state">
    <span className="empty-icon"><FolderOpen size={22} /></span>
    <h3>{title}</h3><p>{description}</p>{children}
  </div>
}

export function Loading({ text = 'Loading records…', count = 3 }: { text?: string; count?: number }) {
  return <div className="loading-state" role="status" aria-label={text}>
    {Array.from({ length: count }, (_, index) => <span className="skeleton" key={index} />)}
  </div>
}

export function ErrorState({ error, retry, children }: { error: unknown; retry?: () => void; children?: ReactNode }) {
  if (!error) return null
  return <div className="notice notice-error" role="alert">
    <AlertCircle size={19} /><div><strong>Action unavailable</strong>
      <p>{error instanceof Error ? error.message : 'Something went wrong. Try again.'}</p>
      {(retry || children) && <div className="notice-actions">{retry && <button type="button" className="button button-small" onClick={retry}>Try again</button>}{children}</div>}
    </div>
  </div>
}

export function Hash({ value }: { value?: string | null }) {
  const [copied, setCopied] = useState(false)
  const [cannotCopy, setCannotCopy] = useState(false)
  useEffect(() => {
    if (!copied) return
    const timer = window.setTimeout(() => setCopied(false), 1600)
    return () => window.clearTimeout(timer)
  }, [copied])
  if (!value) return <span className="muted">Not recorded</span>

  async function copy(hash: string) {
    try {
      await navigator.clipboard.writeText(hash)
      setCannotCopy(false)
      setCopied(true)
    } catch {
      setCannotCopy(true)
    }
  }

  return <div className="hash">
    <code>{value}</code>
    <button type="button" className="icon-button" onClick={() => void copy(value)} aria-label={copied ? 'Copied' : 'Copy SHA-256'} title={copied ? 'Copied' : 'Copy SHA-256'}>
      {copied ? <Check size={15} /> : <Copy size={15} />}
    </button>
    {cannotCopy && <span className="muted hash-note" role="status">Select and copy the digest manually.</span>}
  </div>
}

export function Busy({ children }: { children: ReactNode }) {
  return <><LoaderCircle className="spin" size={16} />{children}</>
}

export function Dialog({ title, onClose, children, drawer = false, busy = false }: {
  title: string; onClose: () => void; children: ReactNode; drawer?: boolean; busy?: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const dialog = ref.current
    dialog?.showModal()
    return () => dialog?.close()
  }, [])

  return <dialog ref={ref} className={drawer ? 'drawer' : 'dialog'} aria-label={title}
    onCancel={event => { event.preventDefault(); if (!busy) onClose() }}
    onClick={event => { if (event.target === ref.current && !busy) onClose() }}>
    <div className="dialog-content">
      <header><h2>{title}</h2><button type="button" className="icon-button" disabled={busy} onClick={onClose} aria-label="Close"><X size={20} /></button></header>
      {children}
    </div>
  </dialog>
}
