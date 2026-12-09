# ScamShield-AI presentation walkthrough

## Aim and architecture

Present ScamShield-AI as an advisory investigation workstation for suspicious email, SMS, and advertisements. Streamlit sends requests to FastAPI. SQLite stores original evidence, hashes, events, analysis attempts, and report metadata. A provider adapter runs mock or external analysis. PDF generation and download verification produce a readable case report. SHA-256 checks detect changes relative to the recorded baseline. An attacker able to replace both data and baseline can defeat that comparison. External signing and anchoring remain proposals.

## Before presenting

Use fictional evidence. Keep the API key and `.env` off screen. Open the app and the saved evaluation report before the session. Confirm the sidebar reports ready. The commands below use dedicated plaintext demo storage and preserve production storage paths. Do not change these paths when retrying a failed startup. Keep the launcher terminal open.

Run from the project root in PowerShell.

```powershell
$env:AI_PROVIDER = 'mock'
$env:DATABASE_PATH = Join-Path (Get-Location) 'storage/presentation/cases.sqlite3'
$env:REPORTS_DIR = Join-Path (Get-Location) 'storage/presentation/reports'
$env:SCAMSHIELD_STORAGE_ENCRYPTION = 'off'
.\scripts\start.ps1
```

Open http://127.0.0.1:8501. If default ports are occupied, use `-ApiPort 8002 -FrontendPort 8503` and open port 8503. Stop both services with Ctrl+C in the launcher terminal. These commands are PowerShell syntax; from Command Prompt first run `powershell -NoProfile`.

The demo storage is local plaintext containing only fictional evidence. To restore the settings in `.env`, stop the launcher and close this PowerShell session. Production encryption, backups, and retention remain separately configured operator features.

## Five-minute walkthrough

1. Explain the architecture and advisory scope in about 45 seconds.
2. Select SMS, paste the example below, and select Preserve and analyze. Show the clearly labeled mock INCONCLUSIVE result. Explain that mock mode exercises the local workflow without assessing message content.
3. Choose Open this investigation. Show the stored text and SHA-256 baseline. Choose Verify integrity and point to VERIFIED. Explain that this checks stored bytes against their recorded baseline.
4. Show AI analysis provenance, including provider, instruction version, attempt status, timestamps, and duration. In mock mode the model field is unavailable. Real model identifiers appear on external attempts.
5. Generate the PDF, download it, and open it. Show the original evidence, advisory result, and forensic record. Download verifies the PDF hash before serving it.
6. Open `evaluation-results/openrouter-test-6000/report.md` and explain the completed live benchmark. State its limitations before answering accuracy questions.

Fictional SMS example

```text
Fictional alert: send your one-time code to claim a prize at https://prize.invalid.
```

## Optional live segment

The completed benchmark supplies recorded live results even when the presentation uses mock mode. If a fresh live segment is appropriate, stop the launcher, retain the same fictional demo storage, set `$env:AI_PROVIDER = 'openrouter'`, and restart `.\scripts\start.ps1`. This uses the private key and model from `.env`. Submit only fictional text using the explicitly labeled acknowledgment button. Requests send text and evidence type to OpenRouter and its downstream provider and may incur charges. Confirm the sidebar provider before clicking. Changing provider requires restarting the API.

For a connectivity error, rate limit, timeout, or invalid response, stop the launcher, set `$env:AI_PROVIDER = 'mock'`, and restart. Demonstrate the offline workflow and use the saved live report. Do not repeatedly resend a request during the presentation. A failed case can retain its evidence and show a failed attempt in provenance.

## Results to present

The dataset has 24 development and 48 test messages. Both splits were authored synthetically. The same 48 test messages were scored by the fixed rule baseline and the external model.

| Measure | Rule baseline | OpenRouter completed run |
|---|---:|---:|
| Accuracy | 64.6% | 89.6% |
| Scam precision | 73.3% | 85.7% |
| Scam recall | 45.8% | 100% |
| Scam F1 | 0.564 | 0.923 |
| False positives | 4 | 4 |
| False negatives | 13 | 0 |
| Abstentions | 0 | 1 |

OpenRouter classified 43 of 48 correctly, with mean latency 7.58 seconds. Accuracy's 95% Wilson interval is 77.8–95.5%. HIGH and MEDIUM map to scam, LOW maps to legitimate, and INCONCLUSIVE maps to abstention. This mapping treats cautious MEDIUM advice as a scam prediction.

The first live run produced 35 invalid responses. A diagnostic showed truncation at the 1,500-token output limit. The completed run used 6,000 tokens after that test-informed operational adjustment. Both reports are preserved. This is a single completed run on an authored synthetic test set, without independent human labels. The interval does not measure dataset bias or establish real-world accuracy. Zero false negatives across 24 authored scam examples does not establish perfect scam detection.

## Answers to likely questions

- Original evidence is preserved separately from advisory summaries and linked analysis attempts.
- A hash match establishes consistency against the stored baseline. It does not establish sender authenticity, collection provenance from an external device, or legal admissibility.
- The system does not classify whether text was AI-generated. Scam risk and text authorship are different questions.
- Keys remain in server configuration. Local API access still requires a trusted machine or the documented protected deployment setup.
- Encrypted mode uses Fernet for the database image and reports, with full-image rewrites intended for small installations. Offline backup, restore, rotation, and retention controls are implemented. Keep old keys for old backups. Retention does not remove backups or securely erase disks.
- Future work includes independent human labeling, adjudication, broader independently authored data, and external signatures or anchoring.

## Review-workflow status

The repository includes a five-case preliminary error review, 120 unlabeled context probes across twelve template families, an independent annotation protocol, and an agreement checker. No independent human labeling or adjudication has been completed. Related variants share templates and cannot be treated as 120 independent observations. Present these materials as prepared future work.
