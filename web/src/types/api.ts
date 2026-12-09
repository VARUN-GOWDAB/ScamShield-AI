export const evidenceTypes = ['EMAIL', 'SMS', 'ADVERTISEMENT'] as const
export const riskLevels = ['HIGH', 'MEDIUM', 'LOW', 'INCONCLUSIVE'] as const
export const analysisStatuses = ['ANALYSIS_COMPLETED', 'ANALYSIS_FAILED', 'PENDING_AI_ANALYSIS'] as const

export type EvidenceType = typeof evidenceTypes[number]
export type RiskLevel = typeof riskLevels[number]

export interface AnalyzeRequest {
  evidence_type: EvidenceType
  content: string
  acknowledge_external_ai: boolean
}

export interface ReanalyzeRequest {
  replace_completed: boolean
  acknowledge_external_ai: boolean
}

export interface Indicator {
  evidence_quote: string
  explanation: string
}

export interface AnalysisAttempt {
  attempt_id: string
  case_id: string
  provider: string
  configured_model: string | null
  reported_model: string | null
  prompt_version: string | null
  prompt_sha256: string | null
  provider_response_id: string | null
  trigger: 'INITIAL' | 'RETRY' | 'REPLACEMENT'
  started_at: string
  completed_at: string | null
  duration_ms: number | null
  status: 'RUNNING' | 'SUCCEEDED' | 'FAILED'
  error_code: string | null
}

export interface CaseRecord {
  case_id: string
  evidence_type: EvidenceType
  analysis_status: string
  created_at: string
  evidence_sha256: string | null
  evidence_collected_at: string | null
  analysis_provider: string | null
  analysis_attempt_id: string | null
  risk_level: RiskLevel | null
  scam_type: string | null
  summary: string | null
  indicators: Indicator[] | null
  recommended_actions: string[] | null
  limitations: string[] | null
}

export interface CaseDetail extends CaseRecord {
  original_content: string
  analysis_provenance: AnalysisAttempt | null
  analysis_attempts: AnalysisAttempt[]
}

export interface AnalysisResult extends CaseRecord {
  message: string
  analysis_provenance: AnalysisAttempt | null
}

export interface ForensicEvent {
  event_id: string
  event_type: string
  event_timestamp: string
  details: string
}

export interface IntegrityResult {
  case_id: string
  integrity_status: string
  original_sha256: string | null
  calculated_sha256: string | null
  evidence_collected_at: string | null
  verified_at: string
  message: string
}

export interface Report {
  report_id: string
  case_id: string
  content_sha256: string
  generated_at: string
  download_path: string
}
