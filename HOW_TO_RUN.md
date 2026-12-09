# How to run ScamShield AI

ScamShield AI is a local investigation workstation. One API process stores the evidence. The Streamlit app talks only to that API. Results are advisory: they do not prove fraud, and they do not decide whether text was written by AI.

Use mock mode offline, or configure OpenRouter for live advisory analysis.

## What you need

- Windows PowerShell, or Docker with Docker Compose
- Python 3.12 or newer for a local run
- No API key for mock mode

## Run on Windows

From the project root:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\scripts\start.ps1
```

The script uses the existing project virtual environment and leaves environment files and packages alone. With no `.env`, the application uses its defaults and any settings supplied in the shell. The script starts the API, waits for `/health/ready`, then starts Streamlit with the matching API URL. Keep the launcher terminal open and press Ctrl+C there to stop both processes.

- Workstation: http://127.0.0.1:8501
- API docs: http://127.0.0.1:8000/docs
- Readiness: http://127.0.0.1:8000/health/ready

If a port is occupied, choose different ports with `-ApiPort 8002 -FrontendPort 8503` or close the process if you own it. Startup waits up to 30 seconds per process by default, configurable with `-StartupTimeoutSeconds`. The launcher prints the location of its local logs on success or startup failure.

You can also start the two processes in separate terminals after activating the virtual environment. Check API readiness before launching Streamlit. If you change the manual API port, set `SCAMSHIELD_API_URL` before launching Streamlit.

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log
python -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8501
```

## First use

1. Open http://127.0.0.1:8501.
2. Confirm the sidebar says **Backend ready in mock mode**. Use **Recheck API readiness** after changing settings or restoring storage.
3. Choose an evidence type, paste the message, and choose **Preserve and analyze**.
4. Open the investigation, choose **Verify integrity**, then **Generate PDF report**. The download is served only if the stored PDF still matches its recorded SHA-256 digest.

Mock mode stores the text and returns a labeled inconclusive result. It does not read the message. The sidebar can load a fictional example so you can try the screens.

## Use a live model

Edit `.env`:

```text
AI_PROVIDER=openrouter
OPENROUTER_API_KEY=your-own-key
OPENROUTER_MODEL=a-model-your-account-can-use
```

Restart the API after changing `.env`. The model key stays on the backend. The workstation does not send it to the browser. Pick an OpenRouter model and endpoint supporting structured output through the Responses API. This project does not choose one for you.

OpenRouter and its downstream model provider receive the full evidence text and its type. Use fictional or authorized evidence. The workstation displays this disclosure before each send or resend action. API clients must explicitly include `"acknowledge_external_ai": true` in each external analysis, retry, or replacement request.

## Protect the API

Local mode uses loopback HTTP and allows an empty `SCAMSHIELD_API_KEY` on a trusted workstation. Other local users or processes can potentially reach loopback.

If enabling API-key protection, set the same secret in the backend and Streamlit server environments:

- `SCAMSHIELD_API_KEY` in the backend `.env`
- `SCAMSHIELD_API_KEY` for the Streamlit process. The browser does not configure the key or API URL.

The workstation reads `.env` from the project root. API routes then require this header:

```http
X-API-Key: the-same-value
```

`/health` and `/health/ready` stay open so a process check can run without the key.

For network access keep the API private and use protected mode on both services. Generate a 32-byte hex secret using Python's `secrets.token_hex(32)` in a private session, store it in restricted environment configuration, and restart both processes when rotating it. Serve only the Streamlit workstation through a trusted HTTPS reverse proxy with independent authentication on each path and WebSocket upgrade. Keep both listeners on loopback and block direct network access with firewall rules. An API key authenticates Streamlit to the API. It does not authenticate browser users. Review proxy configuration and its logs before using real evidence.

Configure Streamlit's `browser.serverAddress` for the public hostname and use `server.corsAllowedOrigins` for the exact HTTPS origin if needed. Keep XSRF and CORS enabled. Verify that direct access is blocked and that the proxy requires authentication for the page, API-like Streamlit routes, WebSockets, and downloads.

## Other settings

| Setting | Purpose |
| --- | --- |
| `DATABASE_PATH` | SQLite file. The default is `storage/scamshield.db`. |
| `REPORTS_DIR` | Folder for PDF reports. The default is `reports/`. |
| `SCAMSHIELD_API_URL` | Where the workstation finds the API. The default is `http://127.0.0.1:8000`. |
| `SCAMSHIELD_DEPLOYMENT_MODE` | `local` by default. Use `protected` only with the authenticated HTTPS proxy arrangement above. |
| `LOG_LEVEL` | Backend log level. Logs record case and report ids, not evidence text or secrets. |
| `CORS_ORIGINS` | Comma-separated browser origins. Leave this empty for the Streamlit workstation. |

Do not commit `.env`.

## Run the tests

From the project root, with the virtual environment active:

```powershell
python -m pytest
```

The tests use temporary databases and mocked provider calls.

## Run with Docker

From the project root:

```powershell
docker compose up --build
```

- Workstation: http://127.0.0.1:8501
- API: http://127.0.0.1:8000/docs

The database and PDF files stay in the `scamshield-data` volume. Docker Compose reads `AI_PROVIDER`, `OPENAI_API_KEY`, `OPENAI_MODEL`, and `SCAMSHIELD_API_KEY` from the shell or from a `.env` file in this folder.

The Compose configuration uses internal container binding and loopback-only host publishing. Keep Compose ports private and run one API process for a database file.

## Stop it

Press Ctrl+C in the launcher terminal, or in both server terminals if you started the processes manually.

For Docker:

```powershell
docker compose down
```

`docker compose down` keeps the volume. `docker compose down -v` deletes the database and the stored PDFs.

## If it does not start

- **Backend unreachable** means you should verify the backend process and the API URL in the sidebar.
- If `/health` works but `/health/ready` returns `503`, check its `issues` entries. Restore write access to the SQLite and report directories. Confirm the intended database path before restarting to apply missing migrations. Startup can initialize an empty database at a new path.
- A fatal database startup error prevents the API from listening. Check the launcher log, confirm the intended SQLite file and its directory permissions, and restart after correcting the problem.
- `401` means the Streamlit server key is missing or does not match the API's `SCAMSHIELD_API_KEY`. Check both environments and restart the processes.
- A protected startup error means the server key or deployment settings need correction. Keep loopback bindings and leave Streamlit CORS and XSRF protection enabled.
- `403` with `EXTERNAL_AI_ACKNOWLEDGMENT_REQUIRED` means the OpenAI action needs an explicit acknowledgment for that submission.
- When readiness flags provider settings, check `AI_PROVIDER`, or the OpenAI key and model if using OpenAI, and restart the API. OpenAI readiness checks configuration locally. It does not verify credentials, model access, or network connectivity.
- A completed case stays completed until you turn on **Replace a completed analysis**. A failed replacement keeps the earlier result.
- Open an investigation to see **AI analysis provenance** and expand **Analysis attempt history** to review retries and failures. Newly generated PDFs include the provenance for the displayed advisory result. Older investigations show a legacy notice when provenance is unavailable.
- A `RUNNING` attempt has no recorded completion and may still be executing or may have been interrupted. Restart leaves it intact. You can retry an unfinished case or explicitly replace a completed result.
- A report download returning `409` with a report-integrity message means the stored PDF no longer matches its recorded SHA-256 digest, or the digest metadata is unavailable. The workstation blocks the download and records the outcome in the event history. It does not repair or replace the report.
- Evidence text and its SHA-256 live in the same SQLite file. The hash shows whether the stored text changed. It is not a certified chain of custody.

## Presentation walkthrough

See `docs/DEMO_WALKTHROUGH.md` for the rehearsed mock flow, isolated demo storage, live-mode switch, benchmark summary, and presentation limitations.
