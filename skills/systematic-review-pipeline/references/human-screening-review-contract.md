# Human adjudication and consensus-exclusion audit

Dual AI passes provide operationally separated judgments, not statistically independent human review. Use the term `structurally distinct, information-isolated AI passes`. If both use the same model family, disclose that correlated errors may remain.

## Disagreement adjudication

- Every A1/A2 disagreement requires at least one human reviewer.
- Every record assigned `unresolved_retrieve` by either pass also requires human review, including agreement on that label.
- Every record flagged for abstract-only article-type evidence, conflicting article type, or a primary-trial-signal conflict requires human review even when A1 and A2 agree. Review P1 conflicts first, P2 disagreements/weak-evidence records next, and P3 consensus quality-control samples last.
- `operational_unblinded` is the default for an actual review. After both passes are immutable and audited, the reviewer sees the title/abstract, A1 and A2 decisions, rule IDs, concise rationales, confidence, ambiguity fields, and all evidence anchors. This is AI-assisted human verification, not an independent reference standard.
- `benchmark_blinded` is reserved for validation or accuracy studies. The reviewer first sees only the approved rulebook and bibliographic record and records a preliminary judgment before opening AI outputs.
- Human uncertainty defaults to retrieval. Unresolved material issues escalate to the PI or a second human.
- The adjudication record must identify the reviewer, rule, stage-appropriate evidence, decision, date, and whether blinding was maintained.

## Consensus-exclusion sampling

The purpose is to detect possible false-negative patterns among records excluded by both AI passes. It is a safety audit, not a complete sensitivity estimate.

Default sampling plan:

1. Build the sampling frame from records with `A1=exclude` and `A2=exclude` after both pass files are frozen.
2. Use a recorded random seed.
3. Select at least 59 records, or all when fewer than 59 exist. A sample of 59 gives approximately 95% probability of observing at least one miss if the true miss rate is 5%, assuming simple random sampling.
4. Include at least one record from each primary exclusion-rule stratum when feasible. If there are more strata than the base sample, increase the sample to cover all strata.
5. The human reviewer assesses sampled records using the prespecified run mode. Operational runs may expose the frozen AI outputs; benchmark runs must not.

The PI may prespecify another sample size or stratification before results are viewed. Record the justification.

## Consensus citation-context sampling

Independently sample records assigned `citation_context` by both passes. Stratify by primary rule and article-type evidence strength, use a recorded seed, and select at least 59 records or all when fewer exist. A human reviewer confirms `citation_context`, reroutes the record to exclusion, or rescues it to retrieval. Any reroute requires an error classification and remediation of the implicated stratum. Abstract-only and conflicting records are mandatory individual reviews and do not rely on sampling alone.

## Rescue and remediation

A sampled consensus exclusion is rescued when the human decision is `retrieve` or `unresolved_retrieve`.

If any rescue occurs:

- add the record to the retrieval candidate set;
- classify the error type and implicated rule stratum;
- audit every consensus exclusion in the implicated rule/error stratum, or obtain a dated PI decision for a broader or alternative remediation;
- preserve the original A1/A2 files unchanged;
- record the rescue and remediation in Stage 3 metrics.

For benchmark cases, do not change prompts or rules and rerun until the reference answer is matched. Count the rescue as an observed AI miss and propose any rule change only for a future workflow version.

## Required audit outputs

- disagreement count and human disposition
- consensus-exclusion frame and selected sample
- consensus citation-context frame and selected sample
- seed, target size, actual size, and rule-stratum coverage
- sample rescue count and rescue proportion
- implicated rules/error types
- remediation status
- human-review audit flags and Stage 3 freeze status
