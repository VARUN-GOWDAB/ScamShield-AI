# ScamShield AI web workspace

The React workspace preserves suspicious emails, SMS messages, and advertisements through the existing FastAPI service. It uses that service for advisory analysis, case history, SHA-256 verification, event history, and forensic PDFs. The Streamlit workstation is available separately at port 8501.

## Local development

Use Node.js 20.19+ or 22.12+ and a configured Python backend. For first-time backend setup, follow [the project run guide](../HOW_TO_RUN.md).

Start the API from the repository root. Keep this terminal open.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second terminal, start the web app.

```powershell
cd web
npm ci
npm run dev
```

Open [ScamShield AI](http://localhost:5173). The landing page is available at `/`, and the workspace starts at `/workspace`. Open **Settings** in the workspace to inspect liveness, storage readiness, and the configured provider. **Mock** is suitable for an offline walkthrough. It preserves evidence and returns an inconclusive result without assessing the submitted text.

## Environment and proxy

The defaults work with the services above. Copy [the example environment file](.env.example) to `web/.env.local` only if you need an override.

| Variable | Default | Used by |
| --- | --- | --- |
| `VITE_API_BASE` | `/api` | Browser. Same-origin prefix before `/v1`. |
| `VITE_HEALTH_PATH` | `/health` | Browser. Same-origin liveness and readiness path. |
| `SCAMSHIELD_DEV_API_URL` | `http://127.0.0.1:8000` | Vite development server. Loopback HTTP origin for the upstream API. |
| `SCAMSHIELD_API_KEY` | Unset | Backend and Vite development process. Use the repository root `.env` or the server process environment. |

Vite forwards `/api` and `/health` to the API with the upstream Host header. It rejects cross-origin browser calls to these proxy paths, replaces any incoming `X-API-Key`, and adds the configured server-side key to upstream API requests. Restart Vite after changing proxy settings. Keep API keys out of all `VITE_*` variables.

## Production build

```powershell
npm ci
npm run build
```

Deploy `web/dist/` as static assets. Configure the production reverse proxy to route `/api/*`, `/health`, and `/health/ready` to FastAPI before applying the SPA fallback to `index.html`. Enable same-origin access, preserve the backend’s cache headers, and use a Host value accepted by the backend. For protected deployments, enforce independent operator authentication and HTTPS at the reverse proxy, keep FastAPI private, and inject the backend key server-side. `npm run preview` serves the static build for inspection. Use the production reverse proxy to exercise its API calls.

## Backend contract

| Workspace action | FastAPI endpoint |
| --- | --- |
| Liveness and readiness | `GET /health`, `GET /health/ready` |
| Preserve and analyze | `POST /api/v1/analyze` |
| Overview, history, and evidence vault | `GET /api/v1/cases?limit=…&offset=…` |
| Read the original evidence and stored analysis | `GET /api/v1/cases/{case_id}` |
| Retry or explicitly replace an analysis | `POST /api/v1/cases/{case_id}/analyze` |
| Verify evidence SHA-256 | `POST /api/v1/cases/{case_id}/verify-integrity` |
| Read the forensic timeline | `GET /api/v1/cases/{case_id}/events` |
| List and generate PDFs for a case | `GET` and `POST /api/v1/cases/{case_id}/reports` |
| Download a verified PDF | `GET /api/v1/cases/{case_id}/reports/{report_id}` |

The [API client](src/services/api.ts) contains all HTTP calls. The dashboard reads all case pages for its totals. Unfiltered history and vault listings fetch one page at a time. Case-ID and metadata filters scan paginated API results because the API accepts only limit and offset. The vault derives the last recorded integrity status from forensic events. A new check runs only when requested. Timestamps are displayed in UTC.

For OpenAI and OpenRouter, the workspace requires explicit consent before every submission, retry, or replacement. A readiness check before submission guards against a stale provider display. When the API returns the ID of a case preserved during a failed analysis, the workspace links to that case for a retry. Completed results require a separate confirmation to replace.

## Verification results

The TypeScript check and production build passed. The build emitted two non-blocking Rollup warnings about annotations in Zod.

Headless Chrome exercised Vite and the real FastAPI service using temporary databases and report folders. The browser checks passed for these scenarios.

- Empty dashboard, authenticated proxy requests, cross-origin rejection, and backend unavailability.
- Email, SMS, and advertisement submissions with exact original text, mock-mode disclosure, empty-input validation, and the 20,000-character limit.
- Case history pagination, case-ID search, evidence type, risk and status filters, case details, and analysis replacement confirmation.
- Evidence vault, SHA-256 verification, chronological forensic events, and completed analysis provenance.
- PDF creation and download with a digest check against the actual downloaded bytes. The API and UI rejected modified and missing PDF fixtures.
- OpenRouter consent and renewed consent after editing the draft. A controlled provider failure exercised the preserved-case link and retry flow without calling a live provider.
- Layouts at 1920, 1440, 1366, 1024, 768, 390, and 360 pixels, including mobile navigation and table scrolling.

For a local connectivity check after starting both services, run the following in PowerShell.

```powershell
Invoke-RestMethod http://localhost:5173/health/ready
```
