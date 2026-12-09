import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { AlertCircle, CheckCircle2, X } from 'lucide-react'
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'

type Notify = (message: string, tone?: 'success' | 'error') => void
const ToastContext = createContext<Notify | null>(null)

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<{ message: string; tone: 'success' | 'error' }>()
  const reduced = useReducedMotion()
  const notify = useCallback<Notify>((message, tone = 'success') => setToast({ message, tone }), [])
  useEffect(() => {
    if (!toast) return
    const timer = window.setTimeout(() => setToast(undefined), 6500)
    return () => window.clearTimeout(timer)
  }, [toast])

  return <ToastContext.Provider value={notify}>
    {children}
    <div className="toast-region" aria-live="polite">
      <AnimatePresence>
        {toast && <motion.div className={'toast toast-' + toast.tone}
          initial={reduced ? false : { opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}>
          {toast.tone === 'error' ? <AlertCircle size={19} /> : <CheckCircle2 size={19} />}
          <p>{toast.message}</p>
          <button className="icon-button" aria-label="Dismiss notification" onClick={() => setToast(undefined)}><X size={16} /></button>
        </motion.div>}
      </AnimatePresence>
    </div>
  </ToastContext.Provider>
}

export function useToast() {
  const notify = useContext(ToastContext)
  if (!notify) throw new Error('ToastProvider is required.')
  return notify
}
