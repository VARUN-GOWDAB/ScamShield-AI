import { createContext, useContext, useEffect, type ReactNode } from 'react'
import { api } from '../services/api'
import { useResource } from './useResource'

function useSystemChecks() {
  const health = useResource(api.health)
  const readiness = useResource(api.readiness)
  const refreshHealth = health.refresh
  const refreshReadiness = readiness.refresh
  useEffect(() => {
    const timer = window.setInterval(() => {
      refreshHealth()
      refreshReadiness()
    }, 45_000)
    return () => window.clearInterval(timer)
  }, [refreshHealth, refreshReadiness])
  return { health, readiness }
}

const SystemContext = createContext<ReturnType<typeof useSystemChecks> | null>(null)

export function SystemProvider({ children }: { children: ReactNode }) {
  const checks = useSystemChecks()
  return <SystemContext.Provider value={checks}>{children}</SystemContext.Provider>
}

export function useSystem() {
  const context = useContext(SystemContext)
  if (!context) throw new Error('SystemProvider is required.')
  return context
}
