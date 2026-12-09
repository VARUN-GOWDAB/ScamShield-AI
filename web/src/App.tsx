import { lazy, Suspense, useEffect } from 'react'
import { BrowserRouter, Link, Route, Routes, useLocation } from 'react-router-dom'
import { Empty, Loading } from './components/common'
import Landing from './pages/Landing'

const Workspace = lazy(() => import('./components/Workspace'))
const Overview = lazy(() => import('./pages/Overview'))
const NewInvestigation = lazy(() => import('./pages/NewInvestigation'))
const Records = lazy(() => import('./pages/Records'))
const Investigation = lazy(() => import('./pages/Investigation'))
const Integrity = lazy(() => import('./pages/Integrity'))
const Reports = lazy(() => import('./pages/Reports'))
const Settings = lazy(() => import('./pages/Settings'))

function RouteScroll() {
  const { pathname } = useLocation()
  useEffect(() => { window.scrollTo({ top: 0, behavior: 'instant' }) }, [pathname])
  return null
}

function NotFound() {
  return <Empty title="Page not found" description="Select a workspace page to continue.">
    <Link to="/workspace" className="button button-primary">Workspace overview</Link>
  </Empty>
}

export default function App() {
  return (
    <BrowserRouter>
      <RouteScroll />
      <Suspense fallback={<Loading text="Loading workspace…" />}>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/workspace" element={<Workspace />}>
            <Route index element={<Overview />} />
            <Route path="new" element={<NewInvestigation />} />
            <Route path="investigations" element={<Records />} />
            <Route path="investigations/:caseId" element={<Investigation />} />
            <Route path="evidence" element={<Records key="vault" vault />} />
            <Route path="evidence/:caseId/integrity" element={<Integrity />} />
            <Route path="reports" element={<Reports />} />
            <Route path="settings" element={<Settings />} />
            <Route path="*" element={<NotFound />} />
          </Route>
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  )
}