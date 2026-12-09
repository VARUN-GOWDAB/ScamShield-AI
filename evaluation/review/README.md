# Independent review protocol

## Current status

The five version-2 flagged outcomes have preliminary agent notes in `v2-error-review.json`. They await human review. Four were MEDIUM risk mapped to scam and one was INCONCLUSIVE mapped to abstain. That mapping can penalize cautious advice when the benchmark label describes author intent. No model explanations were saved, so category assignments are hypotheses. Preserve the original labels and results.

The 120-message candidate corpus is unlabeled and excluded from benchmark evaluation. It contains twelve authored fictional template families with ten context variants each. It is larger by message count, with substantial within-family dependence. AI authorship and context construction limit representativeness. It does not establish independent authorship or human agreement. Three-state labels allow insufficient evidence to remain explicit. The current binary harness will reject these unlabeled records.

## Label definitions

- `scam` requires textual or supplied-context evidence of deceptive solicitation for money, access, or information. Urgency, a URL, or an ordinary fee alone is insufficient.
- `legitimate` requires sufficient benign transactional or informational context without contradictory deception evidence.
- `uncertain` means authenticity or intent cannot be resolved from the supplied text and context, or the scenario is internally inconsistent.

Do not visit URLs or infer facts beyond the packet. Domains are reserved `.invalid` placeholders. Record a brief rationale citing the text or describing the missing information. Label evidence type mismatches and ambiguous constructions in the rationale. For the version-2 retrospective review, retain original binary ground truth and put proposed corrections in separate annotations.

## Review sequence

1. Recruit two human reviewers who label separately. Give each a copy of `reviewer-template.json`. Set distinct pseudonymous reviewer IDs. Do not show predictions, expected labels, family metadata, or this five-case analysis before annotations are frozen. Reviewers who have seen these results should disclose that exposure. Pseudonyms cannot prove independence.
2. Each reviewer completes every label and rationale. Use distinct saved files. Avoid including personal identifiers in rationales.
3. Run the agreement command below. It rejects missing or duplicate IDs, incomplete labels, mismatched versions, and reused reviewer IDs. It reports raw agreement and unweighted Cohen kappa across three labels. Kappa is undefined when expected agreement is one. Family dependence and class prevalence limit interpretation.
4. A third reviewer examines disagreements and every uncertain case after the independent labels are frozen. Record the final label, rationale, adjudicator ID, and both original annotations separately. Adjudication must not silently rewrite the independent labels. Consistent agreements can also be audited for shared bias.
5. Freeze the adjudicated corpus with a new version and fingerprint. Keep unresolved uncertainty in a separate challenge set. Report how many messages were excluded from binary scoring and why. Allocate whole families to development or test before tuning. With only twelve families, a large message count still gives limited coverage. Add independently authored families before making broader detection claims.

```powershell
.\.venv\Scripts\python.exe -m evaluation.review_agreement reviewer-a.json reviewer-b.json --output evaluation-results/reviewer-agreement.json
```

The agreement tool creates diagnostics only. It does not publish a scored dataset or choose adjudicated labels. Human annotations and adjudication remain pending. No new provider calls are part of this workflow.

## Preliminary error taxonomy

| Category | Affected version-2 IDs | Interpretation to check |
|---|---|---|
| fee_request_overflag | test-legitimate-02, test-legitimate-17 | Ordinary fee requests with verification or prior booking context |
| urgency_overflag | test-legitimate-05 | Public safety urgency without an obvious deceptive solicitation |
| support_context_overflag | test-legitimate-11 | Existing support request and negated remote access |
| abstention_context_gap | test-legitimate-06 | Unverified invoice identity and inconsistent ADVERTISEMENT evidence type |

These categories describe observable cases. They are not established causal explanations of model behavior. The output-budget adjustment after the first test run is an operational change informed by the test set, and must be disclosed in research reporting.
