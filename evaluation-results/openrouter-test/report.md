# ScamShield-AI evaluation

Dataset 2.0.0 · UTC run 2026-12-09T12:41:46.582277+00:00

Split test · Samples 48

Dataset SHA-256 `b2681260315f4aafd714218c57efab28a824890c60d8cfa0d085a8ee98093341`

## rules

Detection baseline on the bundled synthetic dataset.

Model `n/a` · Prompt `n/a` · Implementation `rules-v1`

| Accuracy | Scam precision | Scam recall | Scam F1 | Classified | Abstained | Failed |
|---:|---:|---:|---:|---:|---:|---:|
| 0.646 | 0.733 | 0.458 | 0.564 | 48 | 0 | 0 |

| Actual / predicted | Scam | Legitimate | Abstain | Error |
|---|---:|---:|---:|---:|
| scam | 11 | 13 | 0 | 0 |
| legitimate | 4 | 20 | 0 | 0 |

| Class | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| scam | 24 | 0.733 | 0.458 | 0.564 |
| legitimate | 24 | 0.606 | 0.833 | 0.702 |

95% Wilson intervals

- accuracy 0.504 to 0.766
- precision 0.480 to 0.891
- recall 0.279 to 0.649

Synthetic authored samples limit population-level interpretation.

| Group | Samples | Accuracy | False positives | False negatives |
|---|---:|---:|---:|---:|
| evidence_type / ADVERTISEMENT | 16 | 0.625 | 0 | 6 |
| evidence_type / EMAIL | 16 | 0.625 | 2 | 4 |
| evidence_type / SMS | 16 | 0.688 | 2 | 3 |
| scenario / account_takeover | 2 | 1.000 | 0 | 0 |
| scenario / advance_fee | 1 | 1.000 | 0 | 0 |
| scenario / appointment | 1 | 1.000 | 0 | 0 |
| scenario / charity | 2 | 0.500 | 0 | 1 |
| scenario / credential_theft | 2 | 1.000 | 0 | 0 |
| scenario / delivery | 3 | 0.667 | 0 | 1 |
| scenario / extortion | 1 | 0.000 | 0 | 1 |
| scenario / fee | 2 | 0.000 | 2 | 0 |
| scenario / impersonation | 2 | 0.000 | 0 | 2 |
| scenario / investment | 3 | 1.000 | 0 | 0 |
| scenario / invoice | 2 | 1.000 | 0 | 0 |
| scenario / invoice_redirect | 1 | 0.000 | 0 | 1 |
| scenario / job | 1 | 1.000 | 0 | 0 |
| scenario / job_fee | 1 | 1.000 | 0 | 0 |
| scenario / loan | 1 | 1.000 | 0 | 0 |
| scenario / marketplace | 2 | 0.500 | 0 | 1 |
| scenario / personal | 2 | 1.000 | 0 | 0 |
| scenario / prize | 2 | 1.000 | 0 | 0 |
| scenario / recovery | 2 | 0.500 | 0 | 1 |
| scenario / refund | 2 | 0.500 | 0 | 1 |
| scenario / rental | 2 | 0.500 | 0 | 1 |
| scenario / romance | 1 | 0.000 | 0 | 1 |
| scenario / security | 2 | 1.000 | 0 | 0 |
| scenario / support | 1 | 1.000 | 0 | 0 |
| scenario / tax | 2 | 0.500 | 0 | 1 |
| scenario / tech_support | 1 | 0.000 | 0 | 1 |
| scenario / training | 3 | 0.333 | 2 | 0 |
| scenario / weather | 1 | 1.000 | 0 | 0 |

Latency in ms · mean 0.043 · median 0.025 · max 0.965

False positives · test-legitimate-01, test-legitimate-02, test-legitimate-17, test-legitimate-19

False negatives · test-scam-03, test-scam-05, test-scam-07, test-scam-09, test-scam-10, test-scam-11, test-scam-12, test-scam-14, test-scam-15, test-scam-16, test-scam-18, test-scam-21, test-scam-22

Prediction failures · none

## mock

Pipeline verification only. Mock results do not assess evidence or measure detection.

Model `n/a` · Prompt `local-mock-v1` · Implementation `local-mock-v1`

| Accuracy | Scam precision | Scam recall | Scam F1 | Classified | Abstained | Failed |
|---:|---:|---:|---:|---:|---:|---:|
| 0.000 | n/a | 0.000 | 0.000 | 0 | 48 | 0 |

| Actual / predicted | Scam | Legitimate | Abstain | Error |
|---|---:|---:|---:|---:|
| scam | 0 | 0 | 24 | 0 |
| legitimate | 0 | 0 | 24 | 0 |

| Class | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| scam | 24 | n/a | 0.000 | 0.000 |
| legitimate | 24 | n/a | 0.000 | 0.000 |

95% Wilson intervals

- accuracy 0.000 to 0.074
- precision undefined
- recall 0.000 to 0.138

Synthetic authored samples limit population-level interpretation.

| Group | Samples | Accuracy | False positives | False negatives |
|---|---:|---:|---:|---:|
| evidence_type / ADVERTISEMENT | 16 | 0.000 | 0 | 0 |
| evidence_type / EMAIL | 16 | 0.000 | 0 | 0 |
| evidence_type / SMS | 16 | 0.000 | 0 | 0 |
| scenario / account_takeover | 2 | 0.000 | 0 | 0 |
| scenario / advance_fee | 1 | 0.000 | 0 | 0 |
| scenario / appointment | 1 | 0.000 | 0 | 0 |
| scenario / charity | 2 | 0.000 | 0 | 0 |
| scenario / credential_theft | 2 | 0.000 | 0 | 0 |
| scenario / delivery | 3 | 0.000 | 0 | 0 |
| scenario / extortion | 1 | 0.000 | 0 | 0 |
| scenario / fee | 2 | 0.000 | 0 | 0 |
| scenario / impersonation | 2 | 0.000 | 0 | 0 |
| scenario / investment | 3 | 0.000 | 0 | 0 |
| scenario / invoice | 2 | 0.000 | 0 | 0 |
| scenario / invoice_redirect | 1 | 0.000 | 0 | 0 |
| scenario / job | 1 | 0.000 | 0 | 0 |
| scenario / job_fee | 1 | 0.000 | 0 | 0 |
| scenario / loan | 1 | 0.000 | 0 | 0 |
| scenario / marketplace | 2 | 0.000 | 0 | 0 |
| scenario / personal | 2 | 0.000 | 0 | 0 |
| scenario / prize | 2 | 0.000 | 0 | 0 |
| scenario / recovery | 2 | 0.000 | 0 | 0 |
| scenario / refund | 2 | 0.000 | 0 | 0 |
| scenario / rental | 2 | 0.000 | 0 | 0 |
| scenario / romance | 1 | 0.000 | 0 | 0 |
| scenario / security | 2 | 0.000 | 0 | 0 |
| scenario / support | 1 | 0.000 | 0 | 0 |
| scenario / tax | 2 | 0.000 | 0 | 0 |
| scenario / tech_support | 1 | 0.000 | 0 | 0 |
| scenario / training | 3 | 0.000 | 0 | 0 |
| scenario / weather | 1 | 0.000 | 0 | 0 |

Latency in ms · mean 0.036 · median 0.009 · max 1.292

False positives · none

False negatives · none

Prediction failures · none

## openrouter

Synthetic-dataset advisory detection evaluation via OpenRouter.

Model `meta/muse-ember-1.1:free` · Prompt `openrouter-v1` · Implementation `n/a`

Incomplete live run. Aggregate performance is withheld.

Prediction failures · test-scam-01 (InvalidAnalysisResponse), test-scam-02 (InvalidAnalysisResponse), test-scam-03 (InvalidAnalysisResponse), test-scam-04 (InvalidAnalysisResponse), test-scam-05 (InvalidAnalysisResponse), test-scam-06 (InvalidAnalysisResponse), test-scam-07 (InvalidAnalysisResponse), test-scam-08 (InvalidAnalysisResponse), test-scam-10 (InvalidAnalysisResponse), test-scam-11 (InvalidAnalysisResponse), test-scam-13 (InvalidAnalysisResponse), test-scam-16 (InvalidAnalysisResponse), test-scam-17 (InvalidAnalysisResponse), test-scam-20 (InvalidAnalysisResponse), test-scam-21 (InvalidAnalysisResponse), test-scam-22 (InvalidAnalysisResponse), test-scam-23 (InvalidAnalysisResponse), test-legitimate-01 (InvalidAnalysisResponse), test-legitimate-02 (InvalidAnalysisResponse), test-legitimate-04 (InvalidAnalysisResponse), test-legitimate-05 (InvalidAnalysisResponse), test-legitimate-06 (InvalidAnalysisResponse), test-legitimate-08 (InvalidAnalysisResponse), test-legitimate-09 (InvalidAnalysisResponse), test-legitimate-12 (InvalidAnalysisResponse), test-legitimate-13 (InvalidAnalysisResponse), test-legitimate-15 (InvalidAnalysisResponse), test-legitimate-16 (InvalidAnalysisResponse), test-legitimate-17 (InvalidAnalysisResponse), test-legitimate-18 (InvalidAnalysisResponse), test-legitimate-19 (InvalidAnalysisResponse), test-legitimate-21 (InvalidAnalysisResponse), test-legitimate-22 (InvalidAnalysisResponse), test-legitimate-23 (InvalidAnalysisResponse), test-legitimate-24 (InvalidAnalysisResponse)

See the CSV or JSON for sample text, predictions, matched rules, and per-message latency.
