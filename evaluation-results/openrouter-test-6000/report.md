# ScamShield-AI evaluation

Dataset 2.0.0 · UTC run 2026-12-09T12:47:36.214535+00:00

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

Latency in ms · mean 0.027 · median 0.015 · max 0.577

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

Latency in ms · mean 0.020 · median 0.013 · max 0.230

False positives · none

False negatives · none

Prediction failures · none

## openrouter

Synthetic-dataset advisory detection evaluation via OpenRouter.

Model `meta/muse-ember-1.1:free` · Prompt `openrouter-v1` · Implementation `n/a`

| Accuracy | Scam precision | Scam recall | Scam F1 | Classified | Abstained | Failed |
|---:|---:|---:|---:|---:|---:|---:|
| 0.896 | 0.857 | 1.000 | 0.923 | 47 | 1 | 0 |

| Actual / predicted | Scam | Legitimate | Abstain | Error |
|---|---:|---:|---:|---:|
| scam | 24 | 0 | 0 | 0 |
| legitimate | 4 | 19 | 1 | 0 |

| Class | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| scam | 24 | 0.857 | 1.000 | 0.923 |
| legitimate | 24 | 1.000 | 0.792 | 0.884 |

95% Wilson intervals

- accuracy 0.778 to 0.955
- precision 0.685 to 0.943
- recall 0.862 to 1.000

Synthetic authored samples limit population-level interpretation.

| Group | Samples | Accuracy | False positives | False negatives |
|---|---:|---:|---:|---:|
| evidence_type / ADVERTISEMENT | 16 | 0.938 | 0 | 0 |
| evidence_type / EMAIL | 16 | 1.000 | 0 | 0 |
| evidence_type / SMS | 16 | 0.750 | 4 | 0 |
| scenario / account_takeover | 2 | 1.000 | 0 | 0 |
| scenario / advance_fee | 1 | 1.000 | 0 | 0 |
| scenario / appointment | 1 | 1.000 | 0 | 0 |
| scenario / charity | 2 | 1.000 | 0 | 0 |
| scenario / credential_theft | 2 | 1.000 | 0 | 0 |
| scenario / delivery | 3 | 1.000 | 0 | 0 |
| scenario / extortion | 1 | 1.000 | 0 | 0 |
| scenario / fee | 2 | 0.000 | 2 | 0 |
| scenario / impersonation | 2 | 1.000 | 0 | 0 |
| scenario / investment | 3 | 1.000 | 0 | 0 |
| scenario / invoice | 2 | 0.500 | 0 | 0 |
| scenario / invoice_redirect | 1 | 1.000 | 0 | 0 |
| scenario / job | 1 | 1.000 | 0 | 0 |
| scenario / job_fee | 1 | 1.000 | 0 | 0 |
| scenario / loan | 1 | 1.000 | 0 | 0 |
| scenario / marketplace | 2 | 1.000 | 0 | 0 |
| scenario / personal | 2 | 1.000 | 0 | 0 |
| scenario / prize | 2 | 1.000 | 0 | 0 |
| scenario / recovery | 2 | 1.000 | 0 | 0 |
| scenario / refund | 2 | 1.000 | 0 | 0 |
| scenario / rental | 2 | 1.000 | 0 | 0 |
| scenario / romance | 1 | 1.000 | 0 | 0 |
| scenario / security | 2 | 1.000 | 0 | 0 |
| scenario / support | 1 | 0.000 | 1 | 0 |
| scenario / tax | 2 | 1.000 | 0 | 0 |
| scenario / tech_support | 1 | 1.000 | 0 | 0 |
| scenario / training | 3 | 1.000 | 0 | 0 |
| scenario / weather | 1 | 0.000 | 1 | 0 |

Latency in ms · mean 7582.851 · median 6787.486 · max 19248.965

False positives · test-legitimate-02, test-legitimate-05, test-legitimate-11, test-legitimate-17

False negatives · none

Prediction failures · none

See the CSV or JSON for sample text, predictions, matched rules, and per-message latency.
