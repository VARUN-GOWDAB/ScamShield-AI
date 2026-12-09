# ScamShield-AI evaluation

Dataset 2.0.0 · UTC run 2026-12-09T12:31:50.408922+00:00

Split development · Samples 24

Dataset SHA-256 `b2681260315f4aafd714218c57efab28a824890c60d8cfa0d085a8ee98093341`

## rules

Detection baseline on the bundled synthetic dataset.

Model `n/a` · Prompt `n/a` · Implementation `rules-v1`

| Accuracy | Scam precision | Scam recall | Scam F1 | Classified | Abstained | Failed |
|---:|---:|---:|---:|---:|---:|---:|
| 0.708 | 0.692 | 0.750 | 0.720 | 24 | 0 | 0 |

| Actual / predicted | Scam | Legitimate | Abstain | Error |
|---|---:|---:|---:|---:|
| scam | 9 | 3 | 0 | 0 |
| legitimate | 4 | 8 | 0 | 0 |

| Class | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| scam | 12 | 0.692 | 0.750 | 0.720 |
| legitimate | 12 | 0.727 | 0.667 | 0.696 |

95% Wilson intervals

- accuracy 0.508 to 0.851
- precision 0.424 to 0.873
- recall 0.468 to 0.911

Synthetic authored samples limit population-level interpretation.

| Group | Samples | Accuracy | False positives | False negatives |
|---|---:|---:|---:|---:|
| evidence_type / ADVERTISEMENT | 8 | 0.625 | 2 | 1 |
| evidence_type / EMAIL | 8 | 0.750 | 1 | 1 |
| evidence_type / SMS | 8 | 0.750 | 1 | 1 |
| scenario / legacy_challenge | 24 | 0.708 | 4 | 3 |

Latency in ms · mean 0.041 · median 0.017 · max 0.591

False positives · email-07, sms-08, ad-07, ad-08

False negatives · email-03, sms-03, ad-03

Prediction failures · none

## mock

Pipeline verification only. Mock results do not assess evidence or measure detection.

Model `n/a` · Prompt `local-mock-v1` · Implementation `local-mock-v1`

| Accuracy | Scam precision | Scam recall | Scam F1 | Classified | Abstained | Failed |
|---:|---:|---:|---:|---:|---:|---:|
| 0.000 | n/a | 0.000 | 0.000 | 0 | 24 | 0 |

| Actual / predicted | Scam | Legitimate | Abstain | Error |
|---|---:|---:|---:|---:|
| scam | 0 | 0 | 12 | 0 |
| legitimate | 0 | 0 | 12 | 0 |

| Class | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| scam | 12 | n/a | 0.000 | 0.000 |
| legitimate | 12 | n/a | 0.000 | 0.000 |

95% Wilson intervals

- accuracy 0.000 to 0.138
- precision undefined
- recall 0.000 to 0.242

Synthetic authored samples limit population-level interpretation.

| Group | Samples | Accuracy | False positives | False negatives |
|---|---:|---:|---:|---:|
| evidence_type / ADVERTISEMENT | 8 | 0.000 | 0 | 0 |
| evidence_type / EMAIL | 8 | 0.000 | 0 | 0 |
| evidence_type / SMS | 8 | 0.000 | 0 | 0 |
| scenario / legacy_challenge | 24 | 0.000 | 0 | 0 |

Latency in ms · mean 0.009 · median 0.005 · max 0.091

False positives · none

False negatives · none

Prediction failures · none

See the CSV or JSON for sample text, predictions, matched rules, and per-message latency.
