import { Suspense, useState } from 'react'
import { Link, NavLink, useLocation, useOutlet } from 'react-router-dom'
import { Activity, ArrowUpRight, ChevronRight, CirclePlus, Files, Fingerprint, FolderSearch, LayoutGrid, Menu, Settings, ShieldCheck } from 'lucide-react'
import { MotionConfig, motion, useReducedMotion } from 'framer-motion'
import { SystemProvider, useSystem } from '../hooks/useSystem'
import { label } from '../utils/display'
import { Brand, Dialog, Loading } from './common'
import { ToastProvider } from '../hooks/useToast'

const navigation = [
  { text: 'Overview', path: '/workspace', icon: LayoutGrid },
  { text: 'New Investigation', path: '/workspace/new', icon: CirclePlus },
  { text: 'Investigations', path: '/workspace/investigations', icon: FolderSearch },
  { text: 'Evidence Vault', path: '/workspace/evidence', icon: Fingerprint },
  { text: 'Reports', path: '/workspace/reports', icon: Files },
  { text: 'Settings', path: '/workspace/settings', icon: Settings },
]

function SideContent({ onSelect }: { onSelect?: () => void }) {
  return <>
    <nav aria-label="Workspace navigation" className="workspace-nav">
      {navigation.map(item => <NavLink onClick={onSelect} key={item.path} to={item.path} end={item.path === '/workspace'}>
        <item.icon size={18} /><span>{item.text}</span>
      </NavLink>)}
    </nav>
    <div className="side-footer">
      <div className="side-identity"><ShieldCheck size={17} /><span>Investigation workspace</span></div>
      <Link to="/" onClick={onSelect}>Platform overview <ArrowUpRight size={15} /></Link>
    </div>
  </>
}

function WorkspaceFrame() {
  const [drawer, setDrawer] = useState(false)
  const location = useLocation()
  const outlet = useOutlet()
  const reduced = useReducedMotion()
  const { health, readiness } = useSystem()
  const section = navigation.find(item => item.path !== '/workspace' && (location.pathname === item.path || location.pathname.startsWith(item.path + '/'))) || navigation[0]
  const detail = location.pathname !== section.path && section !== navigation[0]
  const status = health.error ? 'API unavailable'
    : readiness.data?.status === 'ok' ? 'API online'
      : readiness.data ? 'API not ready'
        : readiness.error ? 'Readiness unavailable'
          : 'Checking API'
  return <div className="workspace">
    <a href="#main-content" className="skip-link">Skip to content</a>
    <aside className="sidebar"><div className="side-brand"><Brand to="/workspace" compact /></div><SideContent /></aside>
    <div className="workspace-body">
      <header className="workspace-top">
        <button className="icon-button menu-button" onClick={() => setDrawer(true)} aria-label="Open workspace menu"><Menu size={23} /></button>
        <nav className="breadcrumbs" aria-label="Breadcrumb">
          <Link to="/workspace">Workspace</Link><ChevronRight size={14} />
          {detail ? <><Link to={section.path}>{section.text}</Link><ChevronRight size={14} /><span aria-current="page">{section.text === 'Evidence Vault' ? 'Integrity' : 'Case file'}</span></>
            : <span aria-current="page">{section.text}</span>}
        </nav>
        <Link to="/workspace/settings" className="top-status" aria-label={status + (readiness.data ? ', provider ' + label(readiness.data.provider) : '')}>
          <span className={'status-dot ' + (status === 'API online' ? 'is-ready' : health.error ? 'is-offline' : '')} /><span>{status}</span>
          {readiness.data && <span className="top-provider"><Activity size={14} />{label(readiness.data.provider)}</span>}
        </Link>
      </header>
      <main id="main-content" className="workspace-main" tabIndex={-1}>
        <motion.div key={location.pathname} initial={reduced ? false : { opacity: 0, y: 5 }}
          animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.2 }}>
          <Suspense fallback={<Loading text="Loading page…" />}>{outlet}</Suspense>
        </motion.div>
      </main>
    </div>
    {drawer && <Dialog drawer title="Workspace" onClose={() => setDrawer(false)}><SideContent onSelect={() => setDrawer(false)} /></Dialog>}
  </div>
}

export default function Workspace() {
  return <MotionConfig reducedMotion="user"><ToastProvider><SystemProvider><WorkspaceFrame /></SystemProvider></ToastProvider></MotionConfig>
}
