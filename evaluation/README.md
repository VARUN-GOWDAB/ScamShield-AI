# Reproducible evaluation

From the repository root, with the project dependencies installed:

```powershell
.\.venv\Scripts\python.exe -m evaluation --output-dir evaluation-results
```

The offline command runs the rule baseline and the production mock adapter in dataset order, including when the application environment selects OpenAI. It makes no provider requests and does not open the investigation database. It writes `results.json` with run settings, scores, and all rows, `predictions.csv` with each message and its outcome, and `report.md` with the summary and false-positive and false-negative IDs. Those IDs join to the text and rule hits in CSV or JSON. Predictions and scores are reproducible for the same dataset and implementation. Wall-clock timestamps and measured latencies vary.

## Dataset and privacy

Version 1.0.0 includes 24 authored fictional examples, four per label in each of email, SMS, and advertisement. `scam` means the fictional sender is attempting deception for money, account access, or information. `legitimate` means the fictional sender has a genuine informational, commercial, or security purpose. Labels reflect the authored scenario. Some deceptive messages appear ordinary when read in isolation.

No messages were collected from people, websites, or production evidence. The corpus uses reserved `.invalid` domains and placeholders for accounts and contact details. It has no real credentials or personal data. Keep future additions fictional, replace sensitive details with placeholders, and bump the dataset version when content or labels change. This release is one fixed benchmark split. Its limited size, author-assigned labels, and deliberate hard negatives make it suitable for smoke tests and error analysis, with limited generalizability.

## Rule baseline and scoring

Rules are case-insensitive and each contributes at most once. A credential request adds 3 points. A fee request or gift-card purchase adds 2. A prize claim or guarantee of returns adds 2. Urgency or an account threat adds 1. An HTTP(S) URL adds 1. A score of at least 3 predicts scam. These rules deliberately ignore context such as quotations, negation, and sender verification. Security training examples and legitimate fee requests help expose false positives.

For AI output, HIGH and MEDIUM map to scam, LOW maps to legitimate, and INCONCLUSIVE abstains. The mock always abstains. Its metrics verify pipeline behavior only. Rows are actual labels and columns are predicted classes, abstentions, and errors. Accuracy uses all examples. Class recall includes all examples of that class in its denominator. Precision uses predictions of the relevant class. F1 is calculated from counts, and undefined values are null in JSON. Headline precision, recall, and F1 use scam as the positive class. False-positive and false-negative IDs identify explicit opposite-class predictions. Abstentions and errors are separately inspectable and still reduce accuracy and recall. Latency measures each attempted prediction with a monotonic clock and excludes report writing.

## Optional live evaluation

With `OPENAI_API_KEY` and `OPENAI_MODEL` configured privately, adding `--live-openai` explicitly authorizes the existing OpenAI adapter to send this bundled corpus's evidence text and type, along with the configured model, application instructions, and output schema. This can incur charges. The adapter requests `store=False`. Provider retention is outside this harness's verification. Temperature and seed are unset by the production adapter. Results record the prompt version and fingerprint, model, dataset fingerprint, UTC timestamp, output and timeout settings, and any returned provider identifiers.

An incomplete live run exports sanitized failure classifications and diagnostic rows, withholds aggregate live performance, and exits nonzero. Automated tests use offline logic and mocked provider behavior only.

## Version 2 splits and uncertainty

The default command now selects the 48-message test split of dataset 2.0.0. The original 24 version-1 messages form the development split. All 48 test messages are newly authored fictional examples, balanced across labels and evidence types. Scenarios include credential theft, invoice redirection, investment fraud, rental and job fees, impersonation, recovery fraud, extortion, and legitimate security, training, fee, and transaction messages. Labels record author intent. Some messages cannot establish that intent from text alone.

Use `--split development` for development, `--split test` for final reporting, or `--split all` for diagnostics. `--dataset evaluation/dataset-v1.json --split development` reproduces the legacy corpus. Dataset validation rejects duplicate IDs and exact normalized content. Evidence-type and scenario slices identify error patterns in JSON and Markdown.

The rule implementation and threshold were frozen before running the new test split. Do not tune against its results. Future tuning requires a newly versioned independent test set. The same author created development and test examples, so separation does not establish independence from author bias. These are fixed synthetic splits without external adjudication or a representative sampling frame. Exact duplicate checks do not detect semantic overlap.

Accuracy, scam precision, and scam recall include two-sided 95% Wilson score intervals. Undefined denominators yield null. These intervals describe binomial sampling uncertainty under independent-trial assumptions. They do not quantify author bias, label ambiguity, population performance, or uncertainty in F1. Small scenario slices are descriptive. Mock scores and intervals remain pipeline checks. Live-provider comparison requires a separately authorized run and cannot be inferred from mock output.

Reproduce both offline split reports from the repository root.

```powershell
.\.venv\Scripts\python.exe -m evaluation --split development --output-dir evaluation-results/v2-development
.\.venv\Scripts\python.exe -m evaluation --split test --output-dir evaluation-results/v2-test
```

## Independent annotation

See `review/README.md` for the five-case preliminary error review, the 120-message unlabeled candidate corpus, independent annotation protocol, and agreement command. Human labels and adjudication are pending.
