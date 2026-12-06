# ScamShield-AI evaluation

Dataset 1.0.0 · UTC run 2026-12-06T06:32:43.036154+00:00

Dataset SHA-256 `357397791c6a29fabb8cbab5fae966eebc327b2f6f60d65a287d969e9c19aa10`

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

Latency in ms · mean 0.087 · median 0.033 · max 1.330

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

Latency in ms · mean 0.134 · median 0.018 · max 2.725

False positives · none

False negatives · none

Prediction failures · none

See the CSV or JSON for sample text, predictions, matched rules, and per-message latency.
