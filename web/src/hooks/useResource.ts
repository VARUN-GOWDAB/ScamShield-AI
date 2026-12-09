import { useCallback, useEffect, useState } from 'react'

type Loader<T> = (signal: AbortSignal) => Promise<T>
type Outcome<T> = { data: T; error?: never } | { error: unknown; data?: never }

export function useResource<T>(load: Loader<T> | null) {
  const [revision, setRevision] = useState(0)
  const [result, setResult] = useState<{ load: Loader<T>; revision: number; outcome: Outcome<T> }>()
  const refresh = useCallback(() => setRevision(value => value + 1), [])

  useEffect(() => {
    if (!load) return
    const controller = new AbortController()
    const settle = (outcome: Outcome<T>) => {
      if (!controller.signal.aborted) setResult({ load, revision, outcome })
    }
    load(controller.signal).then(data => settle({ data }), error => settle({ error }))
    return () => controller.abort()
  }, [load, revision])

  const outcome = result?.load === load && result.revision === revision ? result.outcome : undefined
  return { data: outcome?.data, error: outcome?.error, loading: !!load && !outcome, refresh }
}
