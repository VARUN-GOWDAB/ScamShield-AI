import { z } from 'zod'
import type { AnalysisResult, AnalyzeRequest, CaseDetail, CaseRecord, ForensicEvent, IntegrityResult, ReanalyzeRequest, Report } from '../types/api'

function sameOriginPath(configured: string | undefined, fallback: string) {
  const value = configured?.trim().replace(/\/$/, '') || fallback
  if (!/^\/(?:[\w-]+\/?)+$/.test(value)) throw new Error('API configuration must use a same-origin path.')
  return value
}

const base = sameOriginPath(import.meta.env.VITE_API_BASE, '/api') + '/v1'
const health = sameOriginPath(import.meta.env.VITE_HEALTH_PATH, '/health')
const casePath = (id: string) => base + '/cases/' + encodeURIComponent(id)

const fallbackMessages: Record<number, string> = {
  401: 'API authentication failed. Check the server-side proxy configuration.',
  403: 'The API declined this request. Check access or external AI consent.',
  404: 'The requested investigation or report could not be found.',
  409: 'The request conflicts with the current record or its integrity baseline.',
  413: 'The evidence exceeds the request size limit.',
  422: 'Check the evidence fields and try again.',
  429: 'The AI provider is rate limited. Wait before retrying the existing case.',
  502: 'The AI provider did not complete the analysis.',
  503: 'The backend, provider configuration, or storage is unavailable.',
  504: 'The AI provider timed out.',
}

export class ApiError extends Error {
  constructor(message: string, readonly status = 0, readonly code?: string, readonly caseId?: string) {
    super(message)
    this.name = 'ApiError'
  }
}

const readySchema = z.object({
  status: z.enum(['ok', 'not_ready']),
  database: z.string(),
  evidence_storage: z.string(),
  report_storage: z.string(),
  provider: z.enum(['mock', 'openai', 'openrouter', 'unconfigured']),
  provider_configuration: z.string(),
  external_provider: z.string(),
  issues: z.record(z.string(), z.string()),
})
const healthSchema = z.object({ status: z.literal('ok') })
export type Readiness = z.infer<typeof readySchema>
export type Provider = Readiness['provider']
export const isExternal = (provider?: Provider) => provider === 'openai' || provider === 'openrouter'

async function request(path: string, options?: RequestInit): Promise<Response> {
  try {
    return await fetch(path, {
      ...options,
      cache: 'no-store',
      credentials: 'same-origin',
      redirect: 'error',
      headers: {
        Accept: 'application/json, application/pdf',
        ...(options?.body ? { 'Content-Type': 'application/json' } : {}),
      },
    })
  } catch (error) {
    if (options?.signal?.aborted) throw error
    throw new ApiError('The service could not be reached. Check the connection and try again.')
  }
}

async function payload(response: Response): Promise<unknown> {
  if (!response.headers.get('content-type')?.includes('application/json')) return undefined
  try {
    return await response.json()
  } catch (error) {
    if (error instanceof SyntaxError) return undefined
    throw error
  }
}

const failureSchema = z.object({
  detail: z.union([z.string(), z.object({
    message: z.string().optional(),
    code: z.string().optional(),
    case_id: z.string().optional(),
    attempt_id: z.string().optional(),
  })]).optional(),
})

function responseError(response: Response, body: unknown) {
  const detail = failureSchema.safeParse(body).data?.detail
  const data = typeof detail === 'object' ? detail : undefined
  const message = response.status === 401 ? fallbackMessages[401] : typeof detail === 'string' ? detail : data?.message
  // Some read errors identify an invalid stored case. Only link to a preserved case for analysis failures.
  const preserved = data?.attempt_id || (data?.case_id && data.code === 'DATABASE_UNAVAILABLE') || (response.status === 500 && data?.case_id)
  return new ApiError(message || fallbackMessages[response.status] || 'The backend returned an unexpected response.',
    response.status, data?.code, preserved ? data?.case_id : undefined)
}

async function json<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await request(path, options)
  const body = await payload(response)
  if (!response.ok) throw responseError(response, body)
  if (body === undefined) throw new ApiError('The API returned an invalid response. Check the proxy configuration.')
  return body as T
}

const post = (body?: object): RequestInit => ({ method: 'POST', ...(body ? { body: JSON.stringify(body) } : {}) })

async function fetchReadiness(): Promise<Readiness> {
  const response = await request(health + '/ready')
  const body = await payload(response)
  if (response.ok || response.status === 503) {
    const result = readySchema.safeParse(body)
    if (result.success) return result.data
  }
  throw responseError(response, body)
}

let readinessInFlight: Promise<Readiness> | undefined
function readiness() {
  // The readiness endpoint performs a SQLite write probe. Share simultaneous reads.
  readinessInFlight ??= fetchReadiness().finally(() => { readinessInFlight = undefined })
  return readinessInFlight
}

export const api = {
  async health(signal?: AbortSignal) {
    const result = healthSchema.safeParse(await json<unknown>(health, { signal }))
    if (!result.success) throw new ApiError('The liveness check returned an unexpected response.')
    return result.data
  },
  readiness,
  cases(limit: number, offset: number, signal?: AbortSignal) {
    return json<CaseRecord[]>(base + '/cases?' + new URLSearchParams({ limit: String(limit), offset: String(offset) }), { signal })
  },
  async allCases(signal?: AbortSignal) {
    const size = 200
    const records = new Map<string, CaseRecord>()
    for (let offset = 0; ; offset += size) {
      const page = await api.cases(size, offset, signal)
      for (const record of page) records.set(record.case_id, record)
      if (page.length < size) return [...records.values()]
    }
  },
  case(id: string, signal?: AbortSignal) {
    return json<CaseDetail>(casePath(id), { signal })
  },
  analyze(data: AnalyzeRequest) {
    return json<AnalysisResult>(base + '/analyze', post(data))
  },
  reanalyze(id: string, data: ReanalyzeRequest) {
    return json<AnalysisResult>(casePath(id) + '/analyze', post(data))
  },
  verify(id: string) {
    return json<IntegrityResult>(casePath(id) + '/verify-integrity', post())
  },
  events(id: string, signal?: AbortSignal) {
    return json<ForensicEvent[]>(casePath(id) + '/events', { signal })
  },
  reports(id: string, signal?: AbortSignal) {
    return json<Report[]>(casePath(id) + '/reports', { signal })
  },
  generateReport(id: string) {
    return json<Report>(casePath(id) + '/reports', post())
  },
  async download(report: Report) {
    const path = casePath(report.case_id) + '/reports/' + encodeURIComponent(report.report_id)
    const response = await request(path)
    if (!response.ok) throw responseError(response, await payload(response))
    if (!/^application\/pdf(?:;|$)/i.test(response.headers.get('content-type') || '')) {
      throw new ApiError('The backend did not return a PDF.')
    }
    const blob = await response.blob()
    if (!blob.size) throw new ApiError('The backend returned an empty PDF.')
    const safe = (value: string, length: number) => value.replace(/[^a-z0-9_-]/gi, '_').slice(0, length)
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = 'scamshield-' + safe(report.case_id, 64) + '-' + safe(report.report_id, 8) + '.pdf'
    document.body.append(anchor)
    anchor.click()
    anchor.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 30_000)
  },
}
