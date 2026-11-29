# Stage 3 screening transparency contract v1.2

This contract makes dual-pass screening auditable without treating AI-generated rationale as a hidden or authoritative chain of thought. Record concise decision evidence and protocol mapping, not private deliberation.

## Required frozen inputs

- approved Gate 1 specification and hash
- approved eligibility rulebook and hash
- screening corpus with stable record IDs and per-record hashes
- permitted fields visible to each pass
- A1 and A2 prompt identifiers and hashes
- model/provider/runtime identifiers and available execution settings
- reference-answer state: `sealed` or `not_available`

## A1 standard

A1 applies the approved eligibility rules directly. It may exclude only when title/abstract-stage evidence explicitly satisfies an exclusion criterion. Nonreporting defaults to retrieval unless reporting is the target construct. A1 screens every record.

## A2 standard

A2 screens the same complete record set independently and cannot access A1 decisions or aggregates. Before excluding, it challenges exclusion by checking eligible subgroups, alternative terminology, eligible comparators, outcomes or timing likely reported only in full text, companion reports, and ambiguity requiring retrieval. A2 is not instructed to agree with or maximize disagreement from A1.

This is operational independence, not a claim that the two outputs have independent error distributions. Record whether the same or different model family, version, runtime, and prompt were used. Do not call the passes two independent human reviewers.

## Per-record decision data

Each new JSONL row validates against `screening-decision-v1.4.schema.json` and links to one audited model inference event and raw response. Use `criterion_assessments[]`; the v1.1 singular evidence fields are deprecated. Create one assessment for every rule materially used. Reported evidence requires all materially relevant short passages, the true source field, and exact zero-based start/exclusive-end character offsets in the frozen field. `not_reported` requires fields checked and no invented quote. The audit verifies exact field-offset equality.

Do not store unrestricted hidden reasoning. Record the operative rule, evidence used, and decision.

## Decision vocabulary

- `retrieve`: potentially eligible or insufficient evidence to exclude
- `exclude`: explicit title/abstract exclusion rule met
- `citation_context`: predeclared secondary evidence
- `unresolved_retrieve`: material ambiguity with at least two reasonable interpretations that could change eligibility, evidence stratum, or report linkage. Record ambiguity type, description, competing interpretations, consequence, and resolution target. Routine missing abstract detail uses `retrieve`.

## Confidence anchors

- `high`: explicit unambiguous evidence maps directly to a rule
- `moderate`: minor ambiguity that does not change the conservative route
- `low`: material ambiguity; normally retrieve or adjudicate

Confidence is never sufficient evidence for exclusion.

## Automated blocking checks

Before reconciliation, the audit must verify one row per record per pass, identity with the frozen corpus and its per-record hash, complete provenance, exact quote-to-field-offset fidelity, material-rule assessment coverage, A2 information isolation, sealed reference answers, valid rule IDs, and the same approved rulebook version/hash. A2 may not rescue explicit closed-world hard exclusions unless conflicting evidence is documented as `article_type_conflict`. An abstract-only lexical match is not explicit article-type evidence. Every design/report-type exclusion or context route records evidence strength, visible primary-trial signals, whether human review is required, and the reason. Risky agreement between the passes still enters the human queue.

## Required outputs

- blocking and nonblocking audit flags
- audit summary and freeze status
- A1/A2 agreement table
- decision counts, rule-use frequencies, and confidence distributions
- public audit CSV excluding copyrighted evidence excerpts and internal URLs

## Human verification

AI decisions remain provisional. Every disagreement and every unresolved record requires human adjudication. Use `operational_unblinded` by default; use `benchmark_blinded` only when an independent reference judgment is methodologically required. Consensus exclusions still require a reproducible human sample audit. Follow `human-screening-review-contract.md`. Accuracy claims require a separately defined human-adjudicated reference standard.
