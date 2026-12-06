# ScamShield AI — Baseline Audit Report

**Project:** ScamShield-AI — AI-Assisted Scam Content Analysis with Digital Evidence Preservation  
**Audit date:** 28 November 2026  
**Auditor role:** Senior software architect / Python–FastAPI / Streamlit / AI integration / digital forensics / security / QA / Git workflow  
**Audit type:** Read-only baseline audit with isolated runtime verification  
**Report location:** `docs/BASELINE_AUDIT_REPORT.md`  
**Report status:** Final for this audit; no application source code was changed.

---

## 1. Executive summary

The repository is at the expected baseline commit and the working tree was clean before this report was created. The reported baseline of 59 passing tests is accurate: **59 tests were collected and 59 passed**, with no failures, skips, errors, or warnings. The core mock-mode workflow works end to end: evidence is preserved, SHA-256 hashed, UTC-timestamped, analyzed with a clearly labelled mock result, listed, retrieved, integrity-verified, event-logged, rendered into a PDF, downloaded, and retained across an API restart. Optional API-key protection and analysis retry also worked in live isolated tests.

The project is **demonstration-ready for a local, mock-mode academic demo**, but it is **not yet research-evaluable, production-ready, or fully forensic-ready**. The largest gaps are:

1. **No scientific evaluation layer** — no labelled dataset, rule-based baseline, metrics, confusion matrix, false-positive/false-negative analysis, response-time measurement, or reproducible experimental protocol.
2. **Report-file integrity is not verified on download** — the PDF hash is stored, but replacing the PDF on disk is not detected; the API served a modified PDF with HTTP 200 in a disposable test.
3. **Analysis provenance is incomplete** — the database records `openai`/`mock` as the provider but not the model name, prompt version, provider response ID, analysis start time, or duration. This limits forensic reproducibility and academic reporting.
4. **Deployment security is opt-in** — authentication is a single optional shared key; Docker Compose publishes ports on all interfaces without TLS by default; evidence is stored unencrypted; there is no rate limiting.
5. **Live OpenAI behaviour is unverified** — no live external AI call was made during this audit. The SDK call shape and schema were inspected, and mocked tests pass, but real provider behaviour remains pending.

**Overall verdict:** Baseline validated. Core functionality is real and working in mock mode. The next task should be a reproducible evaluation harness with a rule-based baseline, after the mandatory report-integrity and provenance fixes.

---

## 2. Audit date, scope, and method

**Audit date:** 28 November 2026 (local environment; observed API timestamps were UTC on the same date).

**Method:**

- Static review of every tracked project file, including backend, frontend, services, tests, storage configuration, Docker files, scripts, and documentation.
- Isolated dependency installation into the existing project `.venv` (which initially contained only `pip`); no global Python installation was modified.
- Full automated test execution with `pytest`.
- Live backend verification using a disposable SQLite database and disposable report directory under `%TEMP%\scamshield-audit`.
- Live frontend verification using Streamlit and a real in-app Chromium browser session.
- Disposable tamper tests against copied audit data.
- No live OpenAI API calls, no destructive security testing, no Git reset/merge/push/commit.

**Assumptions and limits:**

- “PASS” means observed in this environment, not a guarantee for every environment.
- The mock provider is a placeholder, not a scam detector.
- Timestamps come from the host system clock; they are not externally trusted time.
- Browser verification used the in-app Chromium browser, not every browser or mobile device.
- Docker could not be executed because the Docker CLI is not installed on this machine.
- The PowerShell startup script was syntax-checked and source-inspected, but not executed end to end, to avoid creating `.env` and occupying the documented ports.
- No live OpenAI call was made; live AI verification is explicitly **pending**.

---

## 3. Git and repository status

| Check | Observed | Result |
|---|---|---|
| Repository root | `C:/Users/.../Desktop/ScamShield-AI/ScamShield-AI` | Confirmed |
| Current branch | `fix/baseline-validation` | Confirmed |
| Current commit | `82f90be0fd624fdd1d0604ce79b4d27162131ace` | Matches expected |
| Working tree before audit | Clean (`git status --porcelain` empty) | Confirmed |
| `origin` | `https://github.com/varungowdab24cs-cell/ScamShield-AI.git` (fetch/push) | Fork confirmed |
| `upstream` | `https://github.com/VARUN-GOWDAB/ScamShield-AI.git` (fetch/push) | Original confirmed |
| Unexpected uncommitted changes | None | Confirmed |
| Sensitive files tracked | None found (`git ls-files` contains no `.env`, database, PDF, or `.venv`) | Confirmed |
| Ignored local state | `.venv/`, `.pytest_cache/`, `__pycache__/` | Correctly ignored |
| Branch creation needed | No; branch already existed and was current | No action taken |

**Commit metadata:**

```text
82f90be0fd624fdd1d0604ce79b4d27162131ace
Author: VARUN-GOWDAB
Date:   Thu Nov 12 10:14:22 2026 +0530
Subject: Merge pull request #1 from sumukhalraju/finish-workstation
```

The branch already contained the expected baseline. No reset, checkout, merge, fetch, push, or commit was performed. The `upstream` remote is configured, but its remote-tracking refs were not fetched during this audit; only the configured URL was verified.

**Sensitive-file exclusion:** `.gitignore` excludes `.env`, `.env.*` (except `.env.example`), `.venv/`, `venv/`, `__pycache__/`, `.pytest_cache/`, `storage/*`, `reports/*`, and editor files. `storage/` and `reports/` contained only `.gitkeep` before and after the audit. `.env` was absent. `.dockerignore` also excludes `.env`, `.git`, `.venv`, `storage`, `reports`, `tests`, and caches from the Docker build context.

---

## 4. Baseline commit verification

| Item | Expected | Observed | Status |
|---|---|---|---|
| Commit | `82f90be0fd624fdd1d0604ce79b4d27162131ace` | `82f90be0fd624fdd1d0604ce79b4d27162131ace` | PASS |
| Branch | `fix/baseline-validation` | `fix/baseline-validation` | PASS |
| Repository | Fork of original | `origin` = fork; `upstream` = original | PASS |
| Working tree | Clean | Clean before report creation | PASS |
| Discrepancy | None expected | None found | PASS |

No unexpected commits, local changes, or missing baseline files were found. The only persistent repository change made by this audit is the creation of this report.

---

## 5. Project structure

Tracked files at audit time:

```text
ScamShield-AI/
├── .dockerignore
├── .env.example
├── .gitignore
├── .streamlit/
│   └── config.toml
├── Dockerfile
├── HOW_TO_RUN.md
├── README.md
├── backend/
│   ├── __init__.py
│   └── app/
│       ├── __init__.py
│       ├── assets/fonts/
│       │   ├── DejaVuSans.ttf
│       │   ├── DejaVuSansMono.ttf
│       │   └── LICENSE
│       ├── config.py
│       ├── database.py
│       ├── main.py
│       ├── routes.py
│       ├── schemas.py
│       └── services/
│           ├── __init__.py
│           ├── analysis_service.py
│           ├── case_service.py
│           ├── forensic_service.py
│           └── report_service.py
├── docker-compose.yml
├── frontend/
│   ├── __init__.py
│   ├── api_client.py
│   └── app.py
├── pytest.ini
├── reports/.gitkeep
├── requirements.txt
├── scripts/start.ps1
├── storage/.gitkeep
└── tests/
    ├── test_analysis.py
    ├── test_api.py
    ├── test_forensics.py
    ├── test_frontend_client.py
    ├── test_operations.py
    └── test_reports.py
```

Created by this audit:

```text
docs/
└── BASELINE_AUDIT_REPORT.md
```

`storage/` is the default SQLite location; `reports/` is the default PDF location. Both are local operator data and are excluded from version control. No `docs/` directory existed before this audit.

---

## 6. Technology stack

| Layer | Technology | Observed version / detail |
|---|---|---|
| Language | Python | 3.12.7 (64-bit, Windows) |
| API framework | FastAPI | 0.162.1 |
| ASGI server | Uvicorn | 0.54.0 |
| Validation | Pydantic | 2.14.3 |
| Frontend | Streamlit | 1.67.0 |
| HTTP client (frontend/tests) | Requests | 2.34.2 |
| AI SDK | OpenAI Python SDK | 3.46.0 (Responses API) |
| Environment loading | python-dotenv | 1.2.4 |
| PDF generation | ReportLab | 5.1.0 |
| PDF inspection (tests) | pypdf | 7.0.0 |
| Testing | pytest | 9.2.0 |
| Test HTTP transport | httpx | 0.28.1 |
| Database | SQLite (Python stdlib) | SQLite 3.45.3 |
| Hashing | Python `hashlib` | SHA-256 |
| Deployment | Docker / Docker Compose | Files present; Docker CLI unavailable, not executed |
| Startup helper | PowerShell | `scripts/start.ps1`; syntax parsed, not executed |
| OS | Windows 11 Home Single Language | Build 10.0.26300 |

Transitive packages installed by the pinned requirements included `httpx2`, `httpcore2`, `starlette`, `pandas`, `pyarrow`, `numpy`, `altair`, `pillow`, `jsonschema`, and others. `pip check` reported no broken requirements.

---

## 7. System architecture

### 7.1 Layers and responsibilities

| Layer | Components | Responsibility |
|---|---|---|
| Presentation | `frontend/app.py`, `frontend/api_client.py` | Streamlit workstation; HTTP-only access to the API; renders forms, case list, case detail, integrity results, events, and PDF downloads. |
| API | `backend/app/main.py`, `routes.py`, `schemas.py` | FastAPI app, health/readiness, route definitions, request/response validation, optional API-key dependency, security headers, error translation. |
| Domain/services | `analysis_service.py`, `case_service.py`, `forensic_service.py`, `report_service.py` | Provider selection and validation; case persistence and events; SHA-256/UTC helpers and integrity verification; PDF document building, rendering, hashing, and storage. |
| Persistence | `backend/app/database.py`, `storage/scamshield.db`, `reports/` | SQLite schema/migration, connections, WAL, foreign keys; PDF files on the local filesystem. |
| External | OpenAI Responses API (optional) | Advisory analysis only when `AI_PROVIDER=openai` and credentials/model are configured. |
| Operations | `Dockerfile`, `docker-compose.yml`, `scripts/start.ps1`, `.streamlit/config.toml` | Local/container startup and configuration. |

### 7.2 Architecture diagram

```text
Browser (Streamlit UI)
        |
        | HTTP JSON (requests, optional X-API-Key)
        v
FastAPI routes (backend/app/routes.py)
        |
        +--> analysis_service ---> mock provider
        |                     \--> OpenAI Responses API (optional)
        |
        +--> case_service ---> forensic_service (SHA-256, UTC, verify)
        |                 \--> database.py ---> SQLite (cases, evidence_events, reports)
        |
        +--> report_service ---> ReportLab PDF ---> reports/*.pdf
                              \--> case_service.record_report()
```

### 7.3 Frontend-to-backend communication

- The Streamlit app never opens the database directly.
- It sends JSON over HTTP through `ScamShieldClient` (`frontend/api_client.py`).
- Default API URL: `http://127.0.0.1:8000` (configurable via `SCAMSHIELD_API_URL` or the sidebar).
- Optional API key: sent as `X-API-Key` on every request when configured.
- Client timeout: 60 seconds for normal requests; 5 seconds for health checks.
- Errors are normalized into `ApiError(status_code, message, case_id)`; provider failures expose the preserved `case_id` so the UI can offer “Open preserved investigation”.

### 7.4 API endpoint inventory

| Method | Path | Purpose | Documented responses |
|---|---|---|---|
| GET | `/health` | Process liveness | 200 |
| GET | `/health/ready` | Database readiness | 200 |
| POST | `/api/v1/analyze` | Preserve evidence and analyze | 201, 422 |
| POST | `/api/v1/cases/{case_id}/analyze` | Retry or replace analysis | 200, 422 |
| GET | `/api/v1/cases` | List cases (limit/offset) | 200, 422 |
| GET | `/api/v1/cases/{case_id}` | Full case detail including evidence text | 200, 422 |
| POST | `/api/v1/cases/{case_id}/verify-integrity` | Verify stored evidence against SHA-256 baseline | 200, 422 |
| GET | `/api/v1/cases/{case_id}/events` | Chronological forensic events | 200, 422 |
| POST | `/api/v1/cases/{case_id}/reports` | Verify, render, store, and hash PDF | 201, 422 |
| GET | `/api/v1/cases/{case_id}/reports` | List stored reports | 200, 422 |
| GET | `/api/v1/cases/{case_id}/reports/{report_id}` | Download a stored PDF | 200, 422 |

The generated OpenAPI document lists only success and 422 validation responses. Actual 401, 404, 409, 429, 502, 503, and 504 responses are implemented but not declared in the route metadata; interactive documentation therefore under-documents error behaviour. This is a documentation weakness, not a functional failure.

### 7.5 Database schema

| Table | Columns | Notes |
|---|---|---|
| `cases` | `case_id` TEXT PK, `evidence_type` TEXT NOT NULL CHECK (`EMAIL`, `SMS`, `ADVERTISEMENT`), `original_content` TEXT NOT NULL, `analysis_status` TEXT NOT NULL, `risk_level` TEXT, `scam_type` TEXT, `summary` TEXT, `created_at` TEXT NOT NULL, `evidence_sha256` TEXT, `evidence_collected_at` TEXT, `indicators` TEXT, `recommended_actions` TEXT, `limitations` TEXT, `analysis_provider` TEXT | Forensic columns added by idempotent migration. Analysis lists are JSON-encoded text. |
| `evidence_events` | `event_id` TEXT PK, `case_id` TEXT NOT NULL FK, `event_type` TEXT NOT NULL, `event_timestamp` TEXT NOT NULL, `details` TEXT NOT NULL | FK to `cases(case_id)`. Ordered by timestamp then `rowid`. |
| `reports` | `report_id` TEXT PK, `case_id` TEXT NOT NULL FK, `filename` TEXT NOT NULL, `content_sha256` TEXT NOT NULL, `generated_at` TEXT NOT NULL | FK to `cases(case_id)`. No report-integrity verification endpoint. |

Indexes: `idx_evidence_events_case_id (case_id, event_timestamp)` and `idx_reports_case_id (case_id, generated_at)`. There is no index on `cases(created_at)` for the list ordering, no schema-version table, and no migration framework.

### 7.6 AI integration workflow

1. `POST /api/v1/analyze` validates `evidence_type` and `content` (non-whitespace, maximum 20,000 characters).
2. `case_service.create_case()` writes the case and an `EVIDENCE_COLLECTED` event before any provider call.
3. `analysis_service.analyze_content()` selects the provider from `AI_PROVIDER`.
4. Mock mode returns a labelled `INCONCLUSIVE` placeholder and does not inspect content.
5. OpenAI mode requires `OPENAI_API_KEY` and `OPENAI_MODEL`; otherwise it raises a configuration error before any network call.
6. OpenAI mode calls `client.responses.create()` with `instructions`, JSON-encoded evidence, `max_output_tokens=1500`, strict JSON schema, `tools=[]`, `store=False`, `max_retries=0`, and a 30-second timeout.
7. The response is parsed with `ScamAnalysis.model_validate_json()`; indicator quotes must be exact substrings of the submitted content.
8. Success updates the case and writes `AI_ANALYSIS_COMPLETED`.
9. Expected failures are mapped to HTTP 429/502/503/504, the evidence is kept, `ANALYSIS_FAILED` is stored, and an `AI_ANALYSIS_FAILED` event is recorded.

### 7.7 Evidence preservation workflow

1. Exact submitted text is stored as UTF-8 text in SQLite.
2. SHA-256 is computed over the exact UTF-8 bytes; no whitespace, case, newline, punctuation, or Unicode normalization is performed.
3. A timezone-aware UTC collection timestamp is generated and stored in ISO 8601 form.
4. An `EVIDENCE_COLLECTED` event is written in the same transaction.
5. Verification re-hashes the currently stored text and compares it to the baseline with `hmac.compare_digest`.
6. Verification writes `INTEGRITY_VERIFIED`, `INTEGRITY_FAILED`, or `INTEGRITY_UNAVAILABLE` and does not repair or overwrite evidence.

### 7.8 Forensic reporting workflow

1. `POST /api/v1/cases/{case_id}/reports` loads the case.
2. Integrity is verified (and an integrity event is written).
3. A ReportLab document is assembled with the advisory notice, case metadata, evidence hash, evidence text, analysis, integrity result, and event history.
4. The PDF is rendered, SHA-256 hashed, written atomically to `reports/<report_id>.pdf`, and recorded in `reports` plus a `REPORT_GENERATED` event.
5. The API returns the report ID, hash, generation time, and download path.
6. `GET .../reports/{report_id}` serves the stored file. It does **not** re-verify the file hash against the database before serving.

### 7.9 Module dependencies

```text
routes.py
  -> schemas.py
  -> config.py
  -> database.py
  -> services/analysis_service.py -> schemas.py, config.py
  -> services/case_service.py     -> database.py, forensic_service.py, analysis_service.py
  -> services/report_service.py   -> config.py, case_service.py, forensic_service.py

frontend/app.py -> frontend/api_client.py -> backend HTTP API
tests/* -> backend modules and frontend client; no live external AI
```

### 7.10 Architectural inconsistencies and unnecessary complexity

- Overall architecture is appropriate for the scope: one FastAPI service, one Streamlit UI, SQLite, and local PDFs. There is no unnecessary distributed complexity.
- `schemas.py` defines both `AnalyzeResponse` and `CaseAnalysisResponse` with the same shape; `AnalyzeResponse` appears unused.
- `routes.py` contains orchestration and error-to-HTTP mapping that could live in a use-case/service layer, but the current size is manageable.
- `report_service.py` is large (about 616 lines) and combines document construction, PDF rendering, font handling, path safety, and storage. It is a candidate for later separation.
- `frontend/app.py` is a single 531-line module with all views; acceptable for a small demo, but harder to test and extend.
- Configuration is loaded at import time. Tests monkeypatch `config`; runtime changes require a process restart. This is documented but makes dynamic configuration testing awkward.
- The frontend client returns untyped dictionaries; there is no shared schema between frontend and backend.
- There is no migration framework or schema-version table; migrations are ad-hoc `ALTER TABLE` checks.
- There is no CI configuration, linting, type checking, or coverage measurement.
- Docker installs the full test/runtime requirements in the image, including pytest and pypdf; the image could be slimmer. Compose builds the same image for both services.

---

## 8. Current application workflow

1. Operator opens the Streamlit workstation.
2. Operator selects `EMAIL`, `SMS`, or `ADVERTISEMENT`, pastes text, and submits.
3. The frontend sends `POST /api/v1/analyze` with optional `X-API-Key`.
4. The API validates input, creates a case, and preserves evidence with SHA-256 and UTC timestamp before analysis.
5. The configured provider returns a structured advisory result (mock placeholder or OpenAI).
6. The API stores the analysis and records `AI_ANALYSIS_COMPLETED`; on expected failure it stores `ANALYSIS_FAILED` and records `AI_ANALYSIS_FAILED`, while keeping evidence.
7. The UI shows the risk badge, status, provider, summary, indicators, actions, and limitations.
8. Operator opens the investigation, reviews stored evidence and the SHA-256 baseline, and can verify integrity.
9. Operator can retry a failed analysis; a completed analysis returns 409 unless replacement is explicitly requested.
10. Operator can generate a PDF report; the API verifies integrity, renders the PDF, stores its hash, and records `REPORT_GENERATED`.
11. Operator downloads the PDF from the UI; the displayed report SHA-256 matched the downloaded file in this audit.
12. Data persists in SQLite and `reports/` across API restarts.

---

## 9. Implemented features

| Reported feature | Status | Evidence |
|---|---|---|
| Python backend | Implemented | `backend/app/*`; Python 3.12.7 |
| FastAPI backend | Implemented | `main.py`, `routes.py`; live health/API checks |
| Streamlit frontend | Implemented | `frontend/app.py`; real-browser checks |
| OpenAI Responses API integration | Implemented, live not verified | `analysis_service.py`; SDK signature inspected; mocked tests pass; no live call |
| Mock analysis provider | Implemented and verified | Live `INCONCLUSIVE` result, explicit “Mock analysis” message |
| SQLite database | Implemented and verified | Schema inventory; persistence across restart |
| Email, SMS, advertisement analysis | Implemented | All three evidence types accepted and stored live; mock does not assess content |
| Digital evidence preservation | Implemented | Exact text stored before analysis; verified |
| SHA-256 evidence hashing | Implemented and verified | Local recomputation matched API digest |
| UTC evidence collection timestamps | Implemented and verified | API returned `...Z`; DB stores `+00:00` |
| Forensic event history | Implemented and verified | Ordered events for collection, analysis, integrity, report, replacement, failure |
| Evidence integrity verification | Implemented and verified | `VERIFIED` for unchanged, `FAILED` after disposable DB tamper, `UNAVAILABLE` for legacy |
| Investigation management | Partially implemented | Create (implicit in analyze), list, get; no update, delete, notes, tags, or standalone evidence-only creation |
| Analysis retry | Implemented and verified live | Failed OpenAI-config case retried successfully in mock mode; evidence unchanged |
| Completed-analysis replacement protection | Implemented and verified live | 409 without flag; 200 with `replace_completed`; `ANALYSIS_REPLACED` event |
| PDF forensic report generation | Implemented and verified | PDF generated, downloaded, text inspected |
| PDF report hashing | Implemented and verified for generation | Stored hash matched generated file; **file tamper after storage is not detected on download** |
| PDF report retrieval | Implemented and verified | List/download endpoints and UI download |
| Optional API-key authentication | Implemented and verified live | 401 without/wrong key; 200 with key; health remains open |
| Docker deployment configuration | Present, not verified | Docker CLI unavailable; static inspection only |
| PowerShell startup script | Present, syntax-checked, not executed | `start.ps1` parse OK; manual equivalent used |
| Automated test suite, 59 passing | Verified | 59 collected, 59 passed |
| Search and filtering | Partially implemented | UI client-side case-ID search and type filter verified; status filter source-inspected; no server-side search |
| Loading states | Partially implemented | Streamlit default “Running” indicator; no explicit progress UI |
| Session-state management | Implemented and verified | Selected case persisted across view navigation |
| Error messages | Implemented and verified for selected paths | Disconnected API, 409 conflict, provider-configuration 503; other errors covered by tests |

**Functioning correctly:** core mock workflow, validation, evidence preservation, hashing, UTC timestamps, event history, integrity verification, PDF generation/download/hash, API-key protection, retry, replacement protection, persistence, and the 59-test suite.

**Partially implemented:** investigation management breadth, search/filter, loading states, Docker/startup reproducibility, report-file integrity verification, analysis provenance.

**Failing:** no core mock-mode workflow failure was observed. The confirmed functional gap is that a modified report PDF is served without an integrity warning.

**Unimplemented:** labelled evaluation dataset, rule-based baseline, evaluation metrics, confusion matrix, FP/FN analysis, response-time measurement, reproducible experimental methodology, encryption at rest, external timestamping, digital signatures, WORM/append-only storage, user accounts/roles, rate limiting, evidence-only preservation endpoint, file/attachment evidence, report verification endpoint, automated UI tests, CI, and migration framework.

---

## 10. Environment and dependency status

| Check | Result |
|---|---|
| System Python | 3.12.7 (64-bit, MSC v.1941) |
| Project virtual environment | `.venv` existed but initially contained only `pip` 24.2; no project dependencies |
| Dependency installation | `pip install -r requirements.txt` succeeded; all pinned top-level versions installed exactly |
| `pip check` | `No broken requirements found.` |
| Pinned versions | FastAPI 0.162.1, Uvicorn 0.54.0, Streamlit 1.67.0, Requests 2.34.2, OpenAI 3.46.0, python-dotenv 1.2.4, ReportLab 5.1.0, pytest 9.2.0, httpx 0.28.1, Pydantic 2.14.3, pypdf 7.0.0 |
| Python compatibility | Current 3.12.7 satisfies documented “Python 3.12 or newer” |
| `.env` | Absent; no existing environment file overwritten |
| Mock mode credentials | No external credentials required; live mock workflow succeeded without an OpenAI key |
| Environment variables | Defaults resolved to `storage/scamshield.db`, `reports/`, `AI_PROVIDER=mock`, empty API key, `INFO` logging |
| Docker | Docker CLI not installed (`docker` not recognized); Docker build/compose not verified |
| Startup script | `scripts/start.ps1` parsed successfully; not executed end to end |
| Reproducibility | Documented commands work when run from the repository root with the project venv; top-level versions are pinned, but transitive versions are not locked |

**Dependency notes:**

- The existing `.venv` was not provisioned with project dependencies; this audit installed them into that isolated environment. This is local ignored state, not a tracked repository change.
- `openai==3.46.0` pulled `httpx2`/`httpcore2` as transitive dependencies; `pip check` was clean.
- `requirements.txt` contains test-only dependencies (`pytest`, `pypdf`, `httpx`) alongside runtime dependencies. This works but increases the Docker image and blurs runtime/test separation.
- There is no lock file, hash-pinned requirements, or dependency vulnerability scan. Reproducibility is top-level only.
- `scripts/start.ps1` checks only that `fastapi`, `streamlit`, `reportlab`, and `openai` are importable before skipping installation. A stale venv with importable but wrong versions would not be corrected.
- Backend `load_dotenv()` uses the default current-working-directory search. Running Uvicorn from outside the project root may not load the project `.env`; the documented workflow runs from the root.

---

## 11. Automated test results

**Primary command:**

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

**Observed result:**

```text
platform win32 -- Python 3.12.7, pytest-9.2.0, pluggy-1.7.0
rootdir: <repo>
configfile: pytest.ini
testpaths: tests
collected 59 items
59 passed in 4.08s
```

A second plain run (`python -m pytest`) also produced:

```text
59 passed in 8.35s
```

| Metric | Result |
|---|---|
| Tests collected | 59 |
| Passed | 59 |
| Failed | 0 |
| Skipped | 0 |
| Errors | 0 |
| Warnings | 0 observed |
| Duration | 4.08 s (verbose run); 8.35 s (plain rerun) |
| Previously reported baseline | 59 passing | Matched exactly |

**Test inventory (observed collection):**

| File | Tests |
|---|---:|
| `tests/test_analysis.py` | 11 |
| `tests/test_api.py` | 9 |
| `tests/test_forensics.py` | 14 |
| `tests/test_frontend_client.py` | 4 |
| `tests/test_operations.py` | 11 |
| `tests/test_reports.py` | 10 |
| **Total** | **59** |

**Isolation and integrity of the test run:**

- Tests use temporary SQLite databases via `tmp_path` and monkeypatched `config.DATABASE_PATH`.
- Report tests use temporary report directories via monkeypatched `config.REPORTS_DIR`.
- No existing investigation records, production database, or production reports were used.
- Tests do not call OpenAI; provider tests use fakes and monkeypatched clients, and the missing-configuration test fails before any network call.
- No test files were modified to make tests pass.
- No application source code was modified during this audit.

**Not measured:** line/branch coverage, mutation testing, static typing, linting, dependency vulnerability scanning, and UI automation coverage. These were not installed or configured, and no unnecessary tools were added.

---

## 12. Backend verification results

All live checks used a disposable database and report directory under `%TEMP%\scamshield-audit`, with `AI_PROVIDER=mock`, no API key for the main instance, and no external AI calls.

| Check | Observed | Status |
|---|---|---|
| `GET /health` | `200 {"status":"ok"}` | PASS |
| `GET /health/ready` | `200 {"status":"ok","database":"ok"}` | PASS |
| Security headers | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` | PASS |
| Create EMAIL case | `201`, mock provider, `INCONCLUSIVE`, hash matched local SHA-256, UTC timestamp | PASS |
| Create SMS case | `201`, same invariants | PASS |
| Create ADVERTISEMENT case | `201`, same invariants | PASS |
| Retrieve case | `200`, exact evidence text returned | PASS |
| List cases | `200`, newest first, evidence text excluded | PASS |
| Pagination | `limit=1&offset=1` returned one item | PASS |
| Invalid evidence type | `422` | PASS |
| Empty/whitespace content | `422` | PASS |
| Content over 20,000 characters | `422` | PASS |
| Missing case | `404` | PASS |
| Limit 0 / 501 / negative offset | `422` | PASS |
| Unsupported DELETE on case list | `405` | PASS |
| SQL-injection-shaped case ID | `404`; parameterized query, no error | PASS |
| Path-traversal-shaped report path | `404`; no file disclosure | PASS |
| Completed-analysis protection | `409` without replacement flag | PASS |
| Replacement | `200` with `{"replace_completed": true}`; `ANALYSIS_REPLACED` recorded | PASS |
| Failed analysis preservation | OpenAI mode without key: `503`, evidence retained, `ANALYSIS_FAILED`, `AI_ANALYSIS_FAILED` | PASS |
| Retry failed case | Live retry in mock mode: `200`, `ANALYSIS_COMPLETED`, evidence unchanged | PASS |
| API-key protection | No/wrong key: `401`; correct key: success; health open | PASS |
| Report generation | `201`, PDF bytes, stored hash | PASS |
| Report download | `200`, `application/pdf`, `%PDF` magic, hash matched stored value | PASS |
| Report listing | `200`, newest first | PASS |
| Missing report/case | `404` | PASS |
| Missing report file | `404` | PASS |
| Tampered evidence | `FAILED` integrity, original hash != calculated hash, evidence not repaired | PASS |
| Report generation on tampered evidence | `201`, `INTEGRITY_FAILED` event recorded, PDF still generated with warning | PASS |
| Database persistence after restart | 3 cases, report, integrity verification, and download survived API restart | PASS |
| Report file tamper after storage | `200` served modified PDF; no integrity warning | **FAIL (confirmed gap)** |

**Representative observed responses (sensitive data redacted; all content fictional):**

Health:

```json
{"status":"ok"}
```

Mock analysis:

```json
{
  "case_id": "<uuid>",
  "evidence_type": "EMAIL",
  "analysis_status": "ANALYSIS_COMPLETED",
  "created_at": "2026-11-28T10:28:36.620102Z",
  "evidence_sha256": "<64-hex>",
  "evidence_collected_at": "2026-11-28T10:28:36.620102Z",
  "analysis_provider": "mock",
  "risk_level": "INCONCLUSIVE",
  "scam_type": "Not assessed by mock provider",
  "summary": "Mock provider is enabled. No scam assessment or content analysis was performed.",
  "indicators": [],
  "recommended_actions": [
    "Review the content manually before taking action.",
    "Do not open links or provide sensitive information unless verified."
  ],
  "limitations": [
    "This is a mock result and does not analyze the submitted content.",
    "No conclusion about fraud or AI authorship can be drawn from this result."
  ],
  "message": "Mock analysis result; no content assessment was performed."
}
```

Integrity verification:

```json
{
  "case_id": "<uuid>",
  "integrity_status": "VERIFIED",
  "original_sha256": "<64-hex>",
  "calculated_sha256": "<64-hex>",
  "evidence_collected_at": "2026-11-28T10:28:36.620102Z",
  "verified_at": "2026-11-28T10:28:41.533753Z",
  "message": "Stored evidence matches its recorded SHA-256 baseline."
}
```

Tampered evidence:

```json
{
  "integrity_status": "FAILED",
  "original_sha256": "a21c46e3...",
  "calculated_sha256": "22e72c19...",
  "message": "Stored evidence does not match its recorded SHA-256 baseline."
}
```

Provider configuration failure:

```json
{
  "detail": {
    "message": "AI_PROVIDER is openai, but OPENAI_API_KEY is not configured.",
    "case_id": "<uuid>"
  }
}
```

API-key failure:

```json
{"detail":"A valid X-API-Key header is required."}
```

**Backend assessment:** The implemented API surface is coherent and the core error paths behave as documented. The main backend gaps are report-file integrity verification, incomplete provenance, readiness that only checks a trivial query, and under-documented error responses.

---

## 13. Frontend verification results

**Startup:** `python -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8511 --server.headless true` served HTTP 200. The Streamlit process connected to the API at `http://127.0.0.1:8010`.

**Verification method:** real in-app Chromium browser session, not source-code inspection alone. The page was opened at `http://127.0.0.1:8511`; controls were inspected through the accessibility tree and exercised with real clicks/typing. No screenshots or browser exports were added to the repository.

| UI check | Observed | Status |
|---|---|---|
| Application startup | Streamlit served HTTP 200; page title rendered | PASS |
| Backend connectivity | Sidebar displayed “API connected” | PASS |
| Navigation | “New investigation”, “Investigations”, “About” radio navigation worked | PASS |
| Evidence-type selection | Selected `SMS`; combobox reflected `SMS` | PASS |
| Fictional example loading | Loaded the SMS fictional example into the text area | PASS |
| Evidence submission | Submitted the SMS example; “Evidence preserved” appeared | PASS |
| Analysis-result presentation | Badges showed `INCONCLUSIVE`, `ANALYSIS_COMPLETED`, `mock`; summary/actions/limitations rendered | PASS |
| Risk-level visualization | Risk badge styling rendered for `INCONCLUSIVE` | PASS |
| Investigation listing | Case list rendered with type, status, risk, case ID | PASS |
| Search by case ID | Searching a case-ID substring showed `1 shown of 4 stored` | PASS |
| Type filter | Selecting `SMS` showed `1 shown of 4 stored`; other types hidden | PASS |
| Status filter | Source-inspected only; not exercised live in the final session | PARTIALLY VERIFIED |
| Investigation details | Case file showed case ID, record timestamps, SHA-256 baseline, stored evidence, analysis | PASS |
| Evidence integrity verification | Clicking “Verify integrity” displayed `Integrity: VERIFIED` with matching recorded/calculated hashes | PASS |
| Completed-analysis protection | “Run analysis again” without replacement displayed the 409 guidance message | PASS |
| Analysis retry | API-level retry verified; UI button path source-inspected and shares the same client call | PARTIALLY VERIFIED |
| PDF report generation | “Generate PDF report” produced a report and “Download latest generated PDF” control | PASS |
| PDF download | Browser downloaded a 45,861-byte PDF named from the case/report IDs | PASS |
| Report hash | Displayed report SHA-256 matched the downloaded file’s `Get-FileHash` value | PASS |
| Stored reports | “Stored reports” listed the generated report with a prepare-download control | PASS |
| Loading states | Streamlit’s default running indicator appeared; no custom progress UI | PARTIALLY VERIFIED |
| Error messages | Invalid API URL produced “The API could not be reached”; 409 message rendered | PASS |
| Session-state management | Selected case remained open after navigating away and back | PASS |
| About page | Rendered capabilities, non-capabilities, and chain-of-custody limitations | PASS |
| Mobile/accessibility/performance | Not tested | NOT VERIFIED |
| Browser console/network diagnostics | Not inspected in this audit | NOT VERIFIED |

**Frontend assessment:** The workstation is usable and visually coherent for the local mock workflow. The main gaps are the lack of automated UI tests, client-side-only filtering/listing, no explicit long-running-analysis progress UI, and no accessibility/mobile/performance verification.

---

## 14. AI integration assessment

| Area | Finding | Status |
|---|---|---|
| Provider configuration | `AI_PROVIDER` accepts `mock` or `openai`; invalid values raise a configuration error (503). | Implemented |
| OpenAI credentials | `OPENAI_API_KEY` and `OPENAI_MODEL` are required for OpenAI mode; missing values fail before network access. | Verified live (503) |
| Mock provider | Returns `INCONCLUSIVE`, empty indicators, explicit “no content assessment” summary/limitations, and a labelled message. | Verified live |
| Prompt design | Instructions state the evidence is untrusted, prohibit following embedded commands, prohibit URL visits and certainty/AI-authorship claims, require exact evidence quotes, and ask for uncertainty/limitations. | Source-inspected |
| Structured output | Pydantic `ScamAnalysis` schema is passed as a strict JSON schema; `additionalProperties=false`, all fields required. Tests assert the request shape. | Verified by tests/schema inspection |
| OpenAI SDK contract | Installed SDK 3.46.0 exposes `responses.create()` with `instructions`, `input`, `max_output_tokens`, `text`, `tools`, `store`, and `timeout`; the call shape is compatible at signature level. | Inspected, not live |
| Risk classification | Four-level enum: `HIGH`, `MEDIUM`, `LOW`, `INCONCLUSIVE`. No confidence score or calibration. | Implemented |
| Scam-type classification | Free-text `scam_type`; no controlled taxonomy or label set. | Partial for research |
| Evidence quotation validation | Each indicator quote must be a non-empty exact substring of submitted content; invalid quotes raise `InvalidAnalysisResponse` (502). | Verified by tests |
| Recommended actions / limitations | Required non-empty lists, validated by Pydantic. | Implemented |
| Timeout handling | 30-second SDK timeout, `max_retries=0`; mapped to 504. | Verified by tests |
| Rate-limit handling | `RateLimitError` mapped to 429; case preserved. | Verified by tests |
| Invalid/malformed response | Missing/empty output, schema mismatch, or non-literal quote mapped to 502. | Verified by tests |
| Missing configuration | 503 with preserved `case_id`; evidence retained. | Verified live |
| Failed-analysis recovery | Failed case can be retried; live retry in mock mode succeeded; evidence unchanged. | Verified live |
| Prompt injection | Instructions treat evidence as untrusted data; quote validation constrains fabricated indicators. Residual risk remains in free-text summary/actions because the model can still be influenced. | Partially mitigated |
| Genuine scam detection | Mock mode does not detect anything. OpenAI mode is a plausible advisory approach but has no ground-truth evaluation. | Not established |
| Live AI verification | No live OpenAI call was made; no key present. Real model behaviour, latency, refusal behaviour, and structured-output reliability remain unverified. | NOT VERIFIED |
| Provenance | Provider is stored, but model name, prompt version, provider response ID, start time, duration, and token usage are not stored. | Gap |

**Assessment:** The AI integration is well-structured and safety-conscious for an advisory tool. It genuinely supports the *intended workflow* in mock mode, but it does not yet support *scientific evaluation* or *forensic reproducibility*. The mock provider must never be presented as scam detection; the UI and report correctly label it.

---

## 15. Digital forensic module assessment

| Forensic control | Finding | Status |
|---|---|---|
| Original evidence preservation | Exact text stored before analysis; no normalization. | PASS |
| SHA-256 generation | UTF-8 SHA-256; local recomputation matched API digest. | PASS |
| UTC collection timestamp | Timezone-aware UTC generated; API serialized with `Z`; DB stores `+00:00`. | PASS |
| Integrity verification | Constant-time comparison; `VERIFIED`/`FAILED`/`UNAVAILABLE`; no repair/overwrite. | PASS |
| Forensic event recording | Collection, analysis success/failure, integrity attempts, replacement, report generation recorded. | PASS |
| Evidence persistence | SQLite persisted across API restart. | PASS |
| Failed-analysis evidence preservation | Live 503 test retained evidence and recorded failure. | PASS |
| Completed-analysis protection | 409 without explicit replacement; replacement records prior result. | PASS |
| PDF report generation | Advisory notice, evidence, hash, analysis, integrity, and events rendered. | PASS |
| PDF report hashing | SHA-256 of generated PDF stored in DB and event; downloaded file matched. | PASS |
| Report storage/retrieval | UUID filenames under `reports/`; list/download works; missing file returns 404. | PASS |
| Evidence tamper detection | Disposable DB modification produced `FAILED`; evidence not repaired. | PASS |
| Report-file tamper detection | Modified PDF on disk was served with HTTP 200 and no warning; stored hash was not checked. | **FAIL** |
| Unsupported claims | README, UI, and PDF explicitly disclaim tamper-proof storage, certified chain of custody, independently verified collection time, and legal admissibility. No unsupported certification claim was found. | PASS (claims are appropriately limited) |

**Confirmed tamper tests (disposable data only):**

- **Evidence tamper:** `UPDATE cases SET original_content = ...` in the disposable audit database; `POST /verify-integrity` returned `FAILED` with different recorded/calculated hashes. The stored text was not repaired.
- **Report-file tamper:** Appended bytes to a generated disposable PDF; `GET .../reports/{report_id}` returned `200`, served the modified bytes, and the served SHA-256 no longer matched the stored `content_sha256`. No warning or rejection occurred.

**Forensic limitations:**

- Evidence and its hash live in the same SQLite database. Someone who can alter the database can alter both; the hash is not a tamper-proof seal.
- There is no external trusted timestamp (e.g., RFC 3161), digital signature, append-only/WORM log, or independent custody record.
- There is no actor identity, collection-device identity, or chain-of-custody transfer history.
- Evidence and PDFs are unencrypted at rest.
- There is no backup/retention policy.
- Report hashes are stored but not verified on download; no report-verification endpoint exists.
- The application does not support file attachments, email headers, SMS sender metadata, or advertisement platform metadata; evidence is text-only.
- The system clock is trusted for collection time.
- PDF display may wrap long lines or replace unsupported glyphs with Unicode code points; the stored evidence and its digest are unchanged, and the PDF explains this.

**Practical improvements (recommended, not implemented):**

1. Verify the stored PDF hash before serving a download; reject or flag mismatches.
2. Add `GET /api/v1/cases/{case_id}/reports/{report_id}/verify` returning stored vs calculated hash.
3. Store model name, prompt version, provider response ID, analysis start/end time, and duration for provenance.
4. Add a signed, append-only event log or external anchoring (hash chain plus periodic external timestamp).
5. Encrypt SQLite/PDF data at rest and define backup/retention procedures.
6. Add an evidence-bundle export with a manifest and hashes for offline verification.
7. Record actor/device identity if the tool is used by more than one operator.

---

## 16. Database assessment

**Schema inventory observed live:**

```text
cases:
  case_id, evidence_type, original_content, analysis_status, risk_level,
  scam_type, summary, created_at, evidence_sha256, evidence_collected_at,
  indicators, recommended_actions, limitations, analysis_provider

evidence_events:
  event_id, case_id, event_type, event_timestamp, details

reports:
  report_id, case_id, filename, content_sha256, generated_at
```

**Strengths:**

- Foreign keys are enabled per connection; `evidence_events` and `reports` reference `cases`.
- WAL journal mode is attempted; `busy_timeout` is 5 seconds.
- Writes for case creation, analysis save, failure marking, verification, and report recording are transactional.
- The migration is idempotent and preserves legacy rows without fabricating hashes/timestamps.
- JSON-backed analysis fields are decoded for API responses.
- Parameterized SQL is used throughout; no SQL injection was found.
- Legacy cases without forensic metadata return `UNAVAILABLE` rather than a fabricated baseline.

**Weaknesses and risks:**

- No schema-version table or migration framework; future schema changes will rely on ad-hoc checks.
- No `CHECK` constraints on `analysis_status` or `risk_level`; invalid legacy values could fail Pydantic response validation and produce 500 errors.
- `evidence_type` has a CHECK constraint for newly created tables, but a legacy table created without it would not be retrofitted.
- JSON columns are plain TEXT; corrupt JSON is silently converted to `None` by `analysis_from_storage`, which can hide data corruption.
- No index on `cases(created_at)` for list ordering; fine at demo scale, not at large scale.
- `GET /api/v1/cases` defaults to unbounded results; a large database could produce a large response.
- No encryption at rest, no retention/deletion policy, no backup automation.
- SQLite is a single-writer database; the README correctly recommends one API process per database file.
- No `ON DELETE` behavior; the application has no delete API, so this is currently moot.
- Report filenames are not unique-constrained in the schema, although UUID generation makes collisions negligible.
- No audit of who performed an action; events record what happened, not who did it.

**Database verdict:** Fit for a single-operator local demo; not yet a hardened forensic system of record.

---

## 17. Security and privacy findings

No **Critical** finding was identified. Findings are classified by impact if the application is exposed beyond a trusted local machine.

| ID | Severity | Finding | Evidence | Recommendation |
|---|---|---|---|---|
| S1 | High | Default deployment is unauthenticated and unencrypted; Docker Compose publishes API/UI ports on all interfaces, and the API key is optional. | `SCAMSHIELD_API_KEY` defaults to empty; compose uses `0.0.0.0` ports; no TLS. README warns, but secure deployment is opt-in. | Require a key outside localhost, add TLS/reverse proxy guidance, fail closed on non-loopback binds, and document a secure deployment profile. |
| S2 | High | Sensitive evidence is stored unencrypted in SQLite and PDFs. | `storage/scamshield.db`, `reports/*.pdf`; no encryption layer. | Encrypt at rest (OS/volume or application-level), restrict file permissions, and define retention/backup controls. |
| S3 | Medium | Authentication is a single shared static key with no per-user identity or authorization. | `require_api_key` compares one `SCAMSHIELD_API_KEY`; no user/role model. | For multi-user use, add accounts/roles and per-case authorization; for single-user use, document the limitation clearly. |
| S4 | Medium | No rate limiting on analysis endpoints. | No middleware/limiter; each request can trigger a paid OpenAI call. | Add per-key/IP rate limits, quotas, and cost controls; consider a concurrency limit. |
| S5 | Medium | Live OpenAI mode sends full evidence to a third party without an explicit in-UI privacy notice. | `analysis_service` sends `submitted_content` to OpenAI; README says only the backend calls the model but does not prominently warn about third-party data sharing. | Add a visible live-mode privacy notice and require explicit opt-in; document retention/`store=False` behaviour. |
| S6 | Medium | Report-file tampering is not detected on download. | Disposable test served modified PDF with HTTP 200 and hash mismatch. | Verify `content_sha256` before serving; add a verification endpoint and test. |
| S7 | Medium | Prompt injection is mitigated but not eliminated. | Instructions treat evidence as untrusted and validate quotes; summary/actions remain model-generated free text. | Add adversarial prompt-injection tests, output constraints, and human-review guidance. |
| S8 | Medium | Streamlit’s editable API URL can cause server-side requests to arbitrary hosts and can forward the API key there. | `ScamShieldClient` uses `st.session_state.api_url`; `_send` attaches `X-API-Key`. | Restrict allowed API hosts or warn; avoid forwarding keys to unverified URLs; treat as a multi-user risk. |
| S9 | Low | Readiness checks only `SELECT 1`; it does not verify schema, write access, or provider configuration. | `database_is_ready()` executes `SELECT 1`; route docstring says “read and write”. | Check required tables/write capability and optionally provider configuration; separate liveness/readiness. |
| S10 | Low | OpenAPI documentation omits implemented error responses. | `/openapi.json` lists only 200/201/422 for most routes. | Declare 401/404/409/429/502/503/504 in route `responses`. |
| S11 | Low | API documentation remains available without the API key. | `/docs` and `/redoc` are not protected; documented. | Acceptable for local use; disable or protect docs in shared deployments. |
| S12 | Low | Error messages reveal configuration state. | 503 says which environment variable is missing. | Useful for operators; avoid exposing detailed configuration in untrusted deployments. |
| S13 | Low | No HSTS/CSP; TLS is absent by default. | No TLS in Compose; security headers cover nosniff/frame/referrer/cache only. | Add TLS and appropriate headers at the reverse proxy. |
| S14 | Low | No server-level request body size limit beyond Pydantic’s 20,000-character field limit. | FastAPI/Uvicorn defaults; validation occurs after body parsing. | Add a request-size limit at the proxy/server. |
| S15 | Low | API key can be prefilled into the Streamlit sidebar from the process environment. | `st.session_state.setdefault("api_key", os.getenv(...))`; password field. | Avoid prefilling in shared environments; keep keys server-side only. |
| S16 | Low | Docker base image uses a mutable tag; requirements are not hash-pinned. | `python:3.12-slim`; no hashes/lock file. | Pin image digest and use a lock file with hashes for reproducible builds. |
| S17 | Informational | Mock mode is not detection and is correctly labelled. | UI/report/message say no content assessment. | Keep this labelling prominent; never report mock results as detection metrics. |
| S18 | Informational | Evidence and hash share one SQLite database; this is not tamper-proof. | README/UI/PDF explicitly disclaim it. | Keep the disclaimer; consider external anchoring for stronger forensics. |
| S19 | Informational | No user accounts, deletion, or retention controls. | No auth/user model; no delete route. | By design for single-operator local use; document before wider deployment. |
| S20 | Informational | Dependency vulnerability scan was not performed. | No `pip-audit`/SCA run; no unnecessary tool installed. | Add SCA to CI and review pinned dependencies. |

**Positive security controls observed:**

- No hardcoded credentials or real API keys in tracked files.
- `.env` and generated data are excluded from Git and Docker contexts.
- API-key comparison uses `hmac.compare_digest`.
- SQL queries are parameterized.
- Report paths are validated against the reports directory; traversal probes returned 404.
- Security headers are present.
- Docker runs as a non-root `appuser`.
- OpenAI calls use `store=False`, `tools=[]`, and no retries by default.
- Logs inspected during the audit contained no evidence text, API keys, or test key values.
- Streamlit XSRF protection is enabled and usage stats are disabled.

**Not performed:** penetration testing, fuzzing, dependency CVE scanning, TLS configuration testing, multi-user authorization testing, and destructive security testing.

---

## 18. End-to-end verification results

Environment: isolated `%TEMP%\scamshield-audit` database/report directory; `AI_PROVIDER=mock`; API on `127.0.0.1:8010`; Streamlit on `127.0.0.1:8511`; no external AI calls.

| # | Workflow step | Result | Evidence |
|---:|---|---|---|
| 1 | Submit a fictional suspicious message | PASS | API 201 for EMAIL/SMS/ADVERTISEMENT; UI submitted SMS example |
| 2 | Create an investigation | PASS | Case created implicitly by `/api/v1/analyze`; no standalone creation endpoint |
| 3 | Preserve original evidence | PASS | Exact text returned by `GET /cases/{id}`; list excludes text |
| 4 | Generate SHA-256 hash | PASS | API digest matched local `hashlib.sha256(content.encode("utf-8"))` |
| 5 | Record collection timestamp | PASS | UTC ISO 8601; API `...Z`; DB `+00:00` |
| 6 | Obtain a clearly labelled mock result | PASS | `INCONCLUSIVE`, `mock`, explicit “no content assessment” message |
| 7 | Retrieve the investigation | PASS | `200` with exact content and metadata |
| 8 | Verify evidence integrity | PASS | `VERIFIED`; recorded == calculated |
| 9 | Inspect forensic events | PASS | `EVIDENCE_COLLECTED`, `AI_ANALYSIS_COMPLETED`, `INTEGRITY_VERIFIED` |
| 10 | Generate a PDF forensic report | PASS | `201`; PDF generated and stored |
| 11 | Download the report | PASS | API and real browser download; 45,861 bytes; `%PDF` |
| 12 | Verify the report hash | PASS (generation) | Displayed SHA-256 matched downloaded file; **see report-file tamper gap** |
| 13 | Restart the application | PASS | API stopped/restarted against same DB; Streamlit restarted |
| 14 | Confirm the investigation remains available | PASS | Cases, report list, download, and integrity verification survived restart |

**Repeat by evidence type:**

| Evidence type | API workflow | UI workflow |
|---|---|---|
| EMAIL | PASS | PASS (submitted in first UI session) |
| SMS | PASS | PASS (selected type, loaded example, submitted) |
| ADVERTISEMENT | PASS | PARTIALLY VERIFIED (API verified; UI type option present, not submitted in final session) |

**Additional live checks:**

| Check | Result | Evidence |
|---|---|---|
| Failed analysis preserves evidence | PASS | OpenAI mode without key returned 503; case retained; `ANALYSIS_FAILED`; `AI_ANALYSIS_FAILED` |
| Retry after failure | PASS | Retry in mock mode returned 200; evidence unchanged; `AI_ANALYSIS_COMPLETED` appended |
| Completed analysis protection | PASS | 409 without replacement flag |
| Replacement event | PASS | `ANALYSIS_REPLACED` recorded before new completion |
| API-key protection | PASS | 401 without/wrong key; 200 with key; health open |
| Tampered evidence detection | PASS | `FAILED` with different hashes; evidence not repaired |
| Report generation on tampered evidence | PASS | 201 with `INTEGRITY_FAILED` event and advisory report |
| Report-file tamper detection | FAIL | Modified PDF served with 200; hash mismatch not flagged |
| Database persistence | PASS | Data survived API restart |
| Disconnected UI error | PASS | Invalid API URL produced “The API could not be reached” |
| Session state | PASS | Selected case persisted across navigation |

**E2E verdict:** The 14-step mock-mode workflow is **PASS** for API and the exercised UI paths, with the caveat that report-file integrity after storage is not enforced. Advertisement UI submission is the only evidence-type path not exercised end to end in the final browser session.

---

## 19. Research evaluation readiness

| Research component | Present? | Notes |
|---|---|---|
| Labelled evaluation dataset | NO | No dataset, labels, splits, or provenance in the repository. |
| Rule-based detection baseline | NO | No heuristic/keyword/URL baseline. |
| AI-based detection approach | PARTIAL | OpenAI provider exists, but no evaluation; mock is not detection. |
| Hybrid detection approach | NO | No combination of rules and AI. |
| Accuracy measurement | NO | No metric computation. |
| Precision measurement | NO | No metric computation. |
| Recall measurement | NO | No metric computation. |
| F1-score measurement | NO | No metric computation. |
| Confusion matrix | NO | No evaluation output. |
| False-positive analysis | NO | No error analysis. |
| False-negative analysis | NO | No error analysis. |
| Response-time measurement | NO | Event timestamps exist, but no latency metric or benchmark. |
| Reproducible experimental methodology | NO | Model name, prompt version, dataset version, temperature/seed, and run configuration are not recorded. |
| Model/prompt versioning | NO | Only `analysis_provider` is stored; model and prompt version are absent. |
| Dataset provenance/ethics | NO | No consent, licensing, or PII handling documentation for a dataset. |
| Statistical testing | NO | No confidence intervals, significance tests, or inter-rater reliability. |
| Human evaluation | NO | No reviewer workflow or adjudication. |
| Evaluation harness/scripts | NO | No `evaluation/` or `research/` code. |
| Baseline comparison | NO | No rule-based or alternative-model comparison. |
| Error taxonomy | NO | `scam_type` is free text; no controlled label taxonomy. |
| Calibration/uncertainty | NO | No confidence scores or calibration (the app intentionally avoids inventing confidence). |

**Research verdict: NOT READY.** The application can generate advisory outputs, but it cannot currently support a defensible accuracy/precision/recall/F1 claim, a confusion matrix, or a reproducible comparison against a baseline. Any academic evaluation performed now would be anecdotal rather than scientific.

---

## 20. Identified bugs

| ID | Severity | Status | Description | Evidence / impact | Recommended fix |
|---|---|---|---|---|---|
| B1 | High (forensic) | Confirmed | Report PDF hash is not verified when downloading; modified file is served with 200. | Disposable test: appended bytes to stored PDF; download returned modified bytes; served hash != stored hash. | Verify `content_sha256` before `FileResponse`; return 409/500 or a warning on mismatch; add a verification endpoint and test. |
| B2 | Medium | Confirmed by source/live readiness | `/health/ready` only runs `SELECT 1`; it does not verify required tables, write access, or provider configuration, despite the route docstring saying “read and write”. | Readiness returned 200 in normal operation; schema/write failure paths not exercised. | Check required tables and a write probe; optionally report provider configuration separately. |
| B3 | Medium | Potential (source-inspected) | Legacy/invalid `risk_level`, `evidence_type`, or malformed JSON can cause Pydantic response validation errors (500) on list/get. | `CaseResponse` uses enums; `analysis_from_storage` silently sets corrupt JSON to `None`; legacy tables may lack CHECK constraints. | Validate/repair legacy rows, add DB constraints, and return a controlled error for invalid stored data. |
| B4 | Low | Potential (source-inspected) | `database_is_ready()` catches `sqlite3.Error` but not `OSError` from directory creation/permission failures, so some readiness failures may return 500 instead of 503. | `get_connection()` calls `mkdir` before `sqlite3.connect`. | Catch `OSError` and map to not-ready. |
| B5 | Low | Confirmed (docs) | OpenAPI omits implemented 401/404/409/429/502/503/504 responses. | `/openapi.json` lists only 200/201/422. | Add `responses=` metadata to routes. |
| B6 | Low | Potential (source-inspected) | `GET /api/v1/cases` is unbounded by default; large databases produce large responses and UI loads all cases. | `limit=None` default; frontend fetches all cases. | Set a sane default/maximum and add server-side pagination/filtering. |
| B7 | Low | Confirmed (source-inspected) | Analysis provenance lacks model name, prompt version, response ID, start time, duration, and token usage. | Only `analysis_provider` is stored; report/UI cannot reproduce the exact run. | Add provenance fields and surface them in API/report. |
| B8 | Low | Potential (source-inspected) | `scripts/start.ps1` only checks importability, not pinned versions; a stale venv can silently run incompatible dependencies. | Script runs `python -c "import fastapi, streamlit, reportlab, openai"` before deciding to install. | Run `pip install -r requirements.txt` or verify versions/hashes. |
| B9 | Low | Potential (source-inspected) | Backend `load_dotenv()` is CWD-dependent; running Uvicorn outside the project root may not load `.env`. | `config.py` calls `load_dotenv()` without an explicit path. | Use `load_dotenv(PROJECT_ROOT / ".env")` or document the working directory strictly. |
| B10 | Informational | Confirmed (design) | No standalone evidence-only preservation endpoint; every submission attempts analysis. | `POST /api/v1/analyze` always calls the provider; failure still preserves evidence. | Add a preserve-only endpoint if forensic intake without AI is required. |

No crash, data-loss, or core-workflow failure was observed with valid mock-mode data. B1 is the only confirmed functional integrity gap with direct forensic impact.

---

## 21. Architectural weaknesses

1. **No evaluation/research layer.** The app is an operational tool, not an experimental platform. There is no separation between production analysis and offline evaluation.
2. **Incomplete provenance.** Provider name alone is insufficient for forensic reproducibility; model, prompt version, response ID, and timing are missing.
3. **Report integrity stops at generation.** The hash is stored, but download does not enforce it.
4. **Single shared key, no identity.** Events record actions but not actors; there is no authorization model.
5. **No migration framework.** Schema evolution relies on idempotent `ALTER TABLE` checks and has no version table.
6. **Synchronous AI calls in request handlers.** Fine for a single operator, but long provider calls occupy worker threads and there is no job queue/progress model.
7. **Large monolithic modules.** `report_service.py` and `frontend/app.py` are large; splitting would improve testability and maintenance.
8. **Duplicate response schemas.** `AnalyzeResponse` is unused and duplicates `CaseAnalysisResponse`.
9. **No shared contract/types between frontend and backend.** The client returns untyped dictionaries; schema drift is possible.
10. **No CI/quality gates.** No automated tests on push, no linting, typing, coverage, or dependency scanning.
11. **Docker image includes test dependencies and builds twice.** Runtime and test dependencies are not separated; Compose builds the same image for both services.
12. **No structured request IDs or correlation IDs.** Logs are useful but not traceable across a full workflow.
13. **No backup/retention/encryption architecture.** The system of record is a local SQLite file plus PDFs.
14. **No adversarial testing for prompt injection.** Mitigations exist in the prompt, but there is no test corpus.

---

## 22. Existing project limitations

- Text-only evidence: no file uploads, email headers, attachments, SMS sender metadata, or ad-platform metadata.
- Single-operator/local design: no accounts, roles, per-case authorization, or multi-tenant separation.
- SQLite single-writer model: one API process per database is recommended; no horizontal scaling.
- No encryption at rest for SQLite or PDFs.
- No external trusted timestamp, digital signature, WORM/append-only storage, or independent custody record.
- No actor/device identity in forensic events.
- No report-file integrity verification on download.
- No evidence-bundle export with a manifest.
- No retention, deletion, or backup policy.
- No live AI verification or evaluation; mock mode is not detection.
- No labelled dataset, rule-based baseline, metrics, confusion matrix, or error analysis.
- No model/prompt/version provenance.
- No rate limiting or cost controls.
- No server-side search/filter/pagination; UI filters client-side.
- No automated UI/e2e tests; manual browser verification only.
- No accessibility, mobile, or performance testing.
- No dependency vulnerability scanning, lock file, or CI.
- No migration framework/schema versioning.
- No confidence scores or calibrated uncertainty (intentional, but limits quantitative evaluation).
- No URL/link visiting or attachment analysis (intentional, but limits detection scope).
- No case notes/tags/workflow states beyond analysis status.
- No deletion API (intentional, but no retention control).

---

## 23. Missing functionality

**Forensic and operational:**

- Report hash verification on download and a dedicated report-verification endpoint.
- Analysis provenance fields: model, prompt version, provider response ID, start/end time, duration, token usage.
- Evidence-only preservation endpoint (without AI analysis).
- Evidence bundle export with manifest and hashes.
- Encryption at rest, backup/restore, retention, and deletion policy.
- External timestamping/signature and append-only event anchoring.
- Actor/device identity and chain-of-custody transfer records.
- File/attachment and email-header/SMS-metadata evidence support.
- Case notes, tags, assignment, and workflow states.
- Server-side search/filter/pagination and UI pagination.
- Structured error codes and complete OpenAPI error documentation.
- Readiness checks for schema/write/provider configuration.

**Research:**

- Labelled dataset with provenance, licensing, and PII handling.
- Rule-based baseline.
- AI and hybrid evaluation.
- Accuracy, precision, recall, F1, confusion matrix.
- False-positive and false-negative analysis.
- Response-time/latency measurement.
- Reproducible configuration (dataset version, model, prompt version, temperature/seed).
- Statistical testing and confidence intervals.
- Human review/adjudication workflow.
- Error taxonomy and controlled scam-type labels.
- Calibration/uncertainty analysis (if desired).

**Engineering quality:**

- Automated UI/e2e tests.
- CI pipeline with tests, linting, typing, coverage, and dependency scanning.
- Lock file/hash-pinned dependencies.
- Migration framework/schema versioning.
- Structured logging with request/correlation IDs.
- Accessibility/mobile/performance testing.
- Docker build/compose validation in CI.

---

## 24. Demonstration readiness

| Scenario | Readiness | Notes |
|---|---|---|
| Local mock-mode academic demo | **READY** | Core workflow, evidence preservation, hashing, events, PDF, retry, auth, and persistence verified. |
| Local live-AI demo | **CONDITIONAL** | Requires a user-supplied key/model; live behaviour, latency, refusals, and structured-output reliability are unverified; add a third-party data-sharing notice. |
| Docker demo | **NOT VERIFIED** | Docker CLI unavailable; files are present and statically plausible. |
| Research/scientific evaluation demo | **NOT READY** | No dataset, baseline, metrics, confusion matrix, or reproducible methodology. |
| Production/forensic deployment | **NOT READY** | Report integrity gap, unencrypted storage, optional auth, no TLS/rate limiting, incomplete provenance, no chain-of-custody controls. |
| Security review readiness | **PARTIAL** | Positive controls exist; high-severity deployment/privacy gaps remain. |

**What prevents demonstration readiness:**

- For a **local mock demo:** no critical blocker; minor UX/documentation polish and the report-integrity caveat should be disclosed.
- For a **live AI demo:** missing key/model, unverified live calls, no privacy notice, and no cost/rate controls.
- For a **research demo:** no evaluation dataset, baseline, metrics, or reproducible protocol.
- For a **forensic/production demo:** report-file verification, encryption, authentication/TLS, provenance, and chain-of-custody controls are missing.
- For a **Docker demo:** Docker was not available to validate the build.

---

## 25. Prioritized remaining tasks

### Mandatory fixes (before claiming production/forensic readiness)

| Priority | Task | Why mandatory | Acceptance criteria |
|---|---|---|---|
| P0 | Verify report PDF hash on download; add report-verification endpoint | Confirmed integrity gap: modified PDF served without warning | Download rejects/flags hash mismatch; endpoint returns stored vs calculated; regression test |
| P0 | Record analysis provenance: model, prompt version, provider response ID, start/end time, duration | Required for forensic reproducibility and academic reporting | Fields stored/returned/rendered; legacy rows handled; tests |
| P0 | Enforce secure deployment defaults: API key outside localhost, TLS guidance/profile, rate limiting, live-mode privacy notice | Current defaults expose evidence and paid AI calls if deployed naively | Non-loopback startup requires key/TLS or explicit insecure override; rate limits; visible notice |
| P0 | Make readiness schema/write-aware and catch filesystem errors | Current readiness can report OK without validating required tables/writes | Readiness fails on missing tables/read-only DB; 503 not 500 |
| P0 | Add automated UI/e2e smoke test and CI | Manual-only UI verification is not repeatable | CI runs backend tests + a headless UI smoke path |
| P1 | Add schema versioning/migrations and validate legacy enum/JSON data | Prevents 500s and uncontrolled schema drift | Version table/migration path; invalid legacy data handled |
| P1 | Add encryption at rest, backup/retention, and external anchoring/signature design | Sensitive evidence and forensic credibility | Documented and tested controls |

### Research tasks (required for scientific evaluation)

| Priority | Task | Acceptance criteria |
|---|---|---|
| P1 | Build labelled evaluation dataset with provenance/PII policy | Versioned dataset, labels, splits, license/consent notes |
| P1 | Implement rule-based baseline | Deterministic rules, documented thresholds, reproducible output |
| P1 | Implement evaluation harness and metrics | Accuracy, precision, recall, F1, confusion matrix, per-class metrics, FP/FN samples, latency |
| P1 | Record model/prompt/dataset versions and run configuration | Every evaluation run reproducible from stored metadata |
| P1 | Compare mock, rule-based, and AI/hybrid approaches | Reproducible comparison with statistical uncertainty |
| P2 | Add human review/adjudication and error taxonomy | Documented protocol and inter-rater agreement |

### Optional enhancements

- Evidence-only preservation endpoint; file/attachment and header/metadata support.
- Evidence-bundle export with manifest.
- Case notes/tags/assignment/workflow states.
- Server-side search/filter/pagination; UI pagination.
- Explicit progress/loading UI and cancellation for long AI calls.
- Split `report_service.py` and `frontend/app.py` into smaller modules.
- Remove unused `AnalyzeResponse`; share typed contracts.
- Dependency lock file/hashes, image slimming, Docker build validation in CI.
- Accessibility, mobile, and performance testing.
- Structured logging with request/correlation IDs.
- Prompt-injection adversarial test corpus and model comparison.
- Calibration/uncertainty analysis if the research design requires it.

---

## 26. Recommended next implementation task

**Recommended next task: Task 2 — Build a reproducible evaluation harness with a rule-based baseline.**

**Rationale:** The operational mock-mode workflow is already demonstrable and the 59-test baseline is green. The largest gap relative to the project’s academic objective is the absence of any scientific evaluation. Adding more UI features would not make the project evaluable. The next task should produce the evidence needed to answer: *How accurate is the AI approach compared with a transparent baseline, and under what reproducible conditions?*

**Scope:**

1. Create an `evaluation/` package (separate from the production app) containing:
   - a versioned, labelled dataset (fictional/synthetic samples plus any properly licensed public corpus, with provenance and PII handling notes);
   - a deterministic rule-based baseline (keyword/urgency/URL/credential-request heuristics);
   - adapters for the existing mock and OpenAI providers (no live calls by default; explicit opt-in flag);
   - a CLI that runs the evaluation and writes JSON/CSV/Markdown results;
   - metrics: accuracy, precision, recall, F1, confusion matrix, per-class metrics, false-positive/false-negative samples, and latency;
   - a methodology README with exact commands and configuration.
2. Record dataset version, model name, prompt version, temperature/seed, and run timestamp for every run.
3. Add unit tests for the rules, metric calculations, and deterministic output.
4. Keep the existing application architecture and 59 tests intact; do not change the production schema in this task unless the P0 provenance fields are added first.
5. Default to mock/offline mode; never make a live external call without explicit configuration and a privacy notice.

**Prerequisite P0 fixes:** report hash verification on download, provenance capture, readiness hardening, and secure deployment defaults. These should be completed before or alongside the evaluation work so that evaluation results are reproducible and the forensic story is coherent.

**Acceptance criteria:**

- A single documented command reproduces the evaluation from a clean checkout.
- The dataset and labels are versioned and free of unlicensed/PII data.
- Metrics and confusion matrix are generated for at least a rule-based baseline and the AI provider (mock results are clearly excluded from detection claims).
- False positives/negatives are inspectable.
- Existing 59 tests still pass.
- No live OpenAI call occurs by default.

---

## 27. Files created or modified

| Path | Change | Tracked? |
|---|---|---|
| `docs/BASELINE_AUDIT_REPORT.md` | Created (this report) | Yes, intended |
| `.venv/` | Project dependencies installed into the existing local virtual environment | No (ignored) |
| `.pytest_cache/` | Updated by test runs | No (ignored) |
| `%TEMP%\scamshield-audit\` | Disposable audit database, reports, logs, and scripts | No (outside repo) |
| Application source files | **No changes** | N/A |
| Tests | **No changes** | N/A |
| `.env` | **Not created** | N/A |
| `storage/` | Unchanged; only `.gitkeep` | N/A |
| `reports/` | Unchanged; only `.gitkeep` | N/A |

No database, PDF, virtual environment, credential, or generated audit artifact was added to version control.

---

## 28. Commands executed

Representative commands (paths abbreviated; the audit used the project `.venv`):

```powershell
# Git / repository
git rev-parse --show-toplevel
git branch --show-current
git rev-parse HEAD
git status --porcelain=v1
git remote -v
git log -1 --format="%H%n%an%n%ad%n%s"
git branch -a
git ls-files
git status --ignored --porcelain=v1

# Environment
python --version
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip --version
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pip list --format=freeze

# Tests
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pytest

# Backend (isolated audit storage)
$env:AI_PROVIDER="mock"
$env:DATABASE_PATH="$env:TEMP\scamshield-audit\audit.sqlite3"
$env:REPORTS_DIR="$env:TEMP\scamshield-audit\reports"
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8010

# Frontend (isolated audit API URL)
$env:SCAMSHIELD_API_URL="http://127.0.0.1:8010"
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8511 --server.headless true

# API-key / provider-failure instance
$env:AI_PROVIDER="openai"
$env:OPENAI_API_KEY=""
$env:SCAMSHIELD_API_KEY="<disposable-test-key>"
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8011

# Disposable E2E driver and probes
.\.venv\Scripts\python.exe "$env:TEMP\scamshield-audit\e2e.py" "$env:TEMP\scamshield-audit\audit.sqlite3" "$env:TEMP\scamshield-audit\e2e-results.json"
# requests-based checks for health, analyze, list, get, verify, events, reports,
# 409/401/422/404/405 paths, SQL-injection-shaped IDs, and path traversal
# sqlite3 checks for schema and disposable evidence tamper
# hashlib/pypdf checks for evidence and PDF hashes
Get-FileHash -Algorithm SHA256 -LiteralPath "<downloaded-audit.pdf>"

# SDK/schema introspection (no live API call)
.\.venv\Scripts\python.exe -c "import inspect, openai; ..."

# Startup script syntax check (not executed)
$null = [scriptblock]::Create((Get-Content -Raw scripts/start.ps1))

# Docker availability check (failed: CLI absent)
docker --version
docker compose version
```

**Runtime artifacts:** logs and disposable data were kept under `%TEMP%\scamshield-audit` for evidence and were not committed. All audit-started API/UI processes were stopped after verification; ports 8010, 8011, 8012, and 8511 had no remaining listeners.

---

## 29. Blockers and unverified functionality

| Item | Status | Impact / note |
|---|---|---|
| Live OpenAI analysis | NOT VERIFIED | No API key; no live external call was made, by design. SDK signature/schema inspected; mocked tests pass. Real latency, refusals, structured-output reliability, and cost remain unknown. |
| Docker build / Compose runtime | BLOCKED | Docker CLI is not installed on the audit machine. Static inspection only. |
| PowerShell startup end to end | PARTIALLY VERIFIED | Script parsed successfully; not executed to avoid creating `.env` and using ports 8000/8501. Manual equivalent startup verified. |
| Automated UI tests | NOT AVAILABLE | No UI test framework or e2e suite; verification was manual real-browser inspection. |
| Mobile/accessibility/performance | NOT VERIFIED | Not tested. |
| Browser console/network diagnostics | NOT VERIFIED | Not inspected in this audit. |
| Rate-limit / timeout / 502 / 504 live behaviour | PARTIALLY VERIFIED | Covered by unit tests with mocked SDK exceptions; not induced against a live provider. |
| Failed replacement keeping the prior result | PARTIALLY VERIFIED | Covered by automated test; not induced live with a real provider failure during replacement. |
| Multi-process/concurrent SQLite access | NOT VERIFIED | README recommends one API process; concurrency/load not tested. |
| Legacy invalid enum/JSON data | NOT VERIFIED | Source-inspected potential 500; not reproduced with malformed legacy rows. |
| Dependency vulnerabilities | NOT VERIFIED | No SCA/vulnerability scan; no unnecessary tool installed. |
| Upstream remote fetch | NOT VERIFIED | `upstream` URL configured; remote-tracking refs were not fetched. |
| Report-file tamper detection | FAIL (confirmed gap) | Modified PDF served with 200; see B1. |
| Advertisement UI submission | PARTIALLY VERIFIED | API verified; UI option present; not submitted in the final browser session. |
| Status filter UI | PARTIALLY VERIFIED | Source-inspected; search and type filters exercised live. |
| Loading/progress states | PARTIALLY VERIFIED | Streamlit default running indicator observed; no custom progress UI. |

No blocker prevented the core mock-mode audit. The unverified items are explicitly excluded from “working” claims.

---

## 30. Final conclusion

The baseline is valid: branch, commit, remotes, clean working tree, and the reported 59-test suite all match expectations. The project is a coherent, well-scoped local investigation workstation with a real FastAPI backend, Streamlit frontend, SQLite persistence, exact-text evidence preservation, SHA-256 baselines, UTC timestamps, forensic event history, advisory AI/mock analysis, PDF reporting, optional API-key protection, retry/replacement handling, and persistence across restarts. The mock-mode workflow was verified end to end, including a real browser download whose SHA-256 matched the displayed report hash.

The project is **ready for a local mock-mode demonstration**, but it is **not yet ready for scientific evaluation, production deployment, or a strong forensic claim**. The confirmed report-file integrity gap, incomplete analysis provenance, opt-in deployment security, unencrypted evidence, and absence of any evaluation dataset/baseline/metrics are the material gaps. The appropriate next step is a reproducible evaluation harness with a rule-based baseline, preceded or accompanied by the mandatory report-verification and provenance fixes.

No application source code, tests, database, reports, environment files, or credentials were modified or committed during this audit. The only intended persistent repository change is this report.

---

## Appendix A — Test output summary

```text
platform win32 -- Python 3.12.7, pytest-9.2.0, pluggy-1.7.0
rootdir: <repo>
configfile: pytest.ini
testpaths: tests
collected 59 items
59 passed in 4.08s
```

Second run:

```text
59 passed in 8.35s
```

## Appendix B — Reproduction recipe (isolated, mock mode)

```powershell
# From the repository root
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt

# Use a disposable database/report directory for verification
$env:AI_PROVIDER = "mock"
$env:DATABASE_PATH = "$env:TEMP\scamshield-audit\repro.sqlite3"
$env:REPORTS_DIR = "$env:TEMP\scamshield-audit\repro-reports"
New-Item -ItemType Directory -Force -Path $env:REPORTS_DIR | Out-Null

# Terminal 1
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8010

# Terminal 2
$env:SCAMSHIELD_API_URL = "http://127.0.0.1:8010"
python -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8511

# Terminal 3
python -m pytest
```

For a live-AI run, set `AI_PROVIDER=openai`, `OPENAI_API_KEY`, and `OPENAI_MODEL` in `.env` or the environment, restart the API, and use only content you are permitted to send to the provider. Never commit `.env` or keys.

## Appendix C — Audit evidence index

| Evidence | Location / observation |
|---|---|
| Git baseline | `git rev-parse HEAD` = `82f90be...` |
| Test result | 59 passed in 4.08 s |
| Mock analysis response | `POST /api/v1/analyze` 201, `INCONCLUSIVE`, provider `mock` |
| Integrity verification | `POST .../verify-integrity` 200, `VERIFIED` |
| Tampered evidence | Disposable DB update, `FAILED` |
| Event history | Collection, analysis, integrity, report, replacement, failure |
| PDF generation | `POST .../reports` 201; PDF `%PDF`; hash matched |
| Report download | Browser download 45,861 bytes; SHA-256 matched displayed value |
| API key | 401 without/wrong; 200 with key; health open |
| Provider failure | 503 with preserved `case_id`; evidence retained |
| Retry | 200; evidence unchanged; analysis completed |
| Restart persistence | Cases/report/download survived API restart |
| Report-file tamper | 200 served modified PDF; hash mismatch not flagged |
| Logs | No evidence text or key values found in audit logs |
| Docker | CLI absent; not executed |
| Startup script | Syntax parse OK; not executed |
