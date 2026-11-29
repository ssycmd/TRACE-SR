# Automation runbook

Use this runbook only for the stage currently being executed. The scripts enforce state, provenance, and arithmetic; they do not replace clinical judgment or PI approval.

## Gate 1

Initialize the review project with `scripts/init_review_project.py`, then use the companion question-refiner:

```text
run_gate1_questionnaire.py init PROJECT --topic-id TOPIC --topic "TOPIC"
run_gate1_questionnaire.py status PROJECT
run_gate1_questionnaire.py answer PROJECT --question-id ID --pi-response "..."
run_gate1_questionnaire.py finalize PROJECT --gate1-draft FILE --rulebook-draft FILE --human-readable FILE --approval-statement "..."
run_gate1_questionnaire.py verify PROJECT
```

The runner refuses incomplete mandatory questions and refuses to overwrite frozen Gate 1 artifacts. Finalization also creates `gate1-to-stage2-brief.md` and `stage2-handoff.json`; show the brief to the PI before search construction.

## Stage 2

Draft one logical primary strategy and show its proposed framework blocks. Ask whether the PI wants adjustments, how it should change, and which P, I/E, C, O, design/time/setting, or other elements to include. Record the system proposal and PI response in `search-block-selection.json`; do not generate a paired supplemental precise query. Then create and obtain human approval for `term-candidate-ledger.jsonl`, `search-peer-review.jsonl`, and `sentinel-validation.jsonl`. The term expansion order is fixed and every term requires a provenance source plus include/reject decision. Translate the one strategy once per database/platform, then audit and freeze:

```text
audit_search_design.py --plan search-plan.json --out-dir searches/search_design_audit
freeze_search_plan.py --plan search-plan.json --gate1 gate1-specification.json --stage2-handoff stage2-handoff.json --out-dir searches/search_freeze
audit_search_runs.py --frozen-plan searches/search_freeze/search-plan.frozen.json --runs searches/search-runs.jsonl --out-dir searches/search_audit
```

Create and human-approve `citation-search-plan.json` from overlapping reviews found at Gate 1. Log one row per seed/method in `citation-search-runs.jsonl`, retain hashed source snapshots, and send every discovered candidate into the master corpus. Reviews discovered later in `citation_context` create a versioned addendum rather than an informal side search.

Generate candidate duplicate pairs without deleting records. After a human has decided every pair, create the derived corpus and audit bundle:

```text
generate_dedup_candidates.py --records searches/all-records.jsonl --out searches/dedup/candidates.jsonl
build_dedup_clusters.py --records searches/all-records.jsonl --candidates searches/dedup/candidates.jsonl --pair-decisions searches/dedup/human-pair-decisions.jsonl --out searches/dedup/confirmed-clusters.jsonl
audit_dedup.py --records searches/all-records.jsonl --candidates searches/dedup/candidates.jsonl --pair-decisions searches/dedup/human-pair-decisions.jsonl --clusters searches/dedup/confirmed-clusters.jsonl --cluster-decisions searches/dedup/human-cluster-decisions.jsonl --out-dir searches/dedup/audit
```

An uncertain pair retains both records. A same-study distinct report remains a separate Report_ID and is routed to study linkage. The fixed-point audit blocks if a strong exact-report duplicate remains in the derived corpus. Raw imports remain unchanged.

Citation-search candidates must use the same deduplication procedure and frozen screening rulebook. They are reported separately in the PRISMA `other_methods` pathway.

## Stage 3

Use `run_stage3.py prepare` with the frozen corpus, approved rulebook, separate A1/A2 prompts, sealed-reference status, and a human-review mode. Ordinary reviews default to `operational_unblinded`; validation studies use `benchmark_blinded`:

```text
run_stage3.py prepare PROJECT --run-id RUN --topic-id TOPIC --corpus FILE --rulebook FILE --a1-prompt FILE --a2-prompt FILE --reference-answer-state sealed --review-mode operational_unblinded
run_stage3.py register-pass PROJECT --run-id RUN --pass-id A1 --decisions FILE --provenance FILE --inference-events FILE --raw-responses FILE
run_stage3.py register-pass PROJECT --run-id RUN --pass-id A2 --decisions FILE --provenance FILE --inference-events FILE --raw-responses FILE
run_stage3.py audit-passes PROJECT --run-id RUN
```

`prepare` writes one immutable `model_requests.jsonl` row per corpus record and pass. Execute those requests with an actual model, retaining each raw structured response and one `model-inference-event` row. A deterministic adapter may transport or validate data but cannot create the scientific decision. `register-pass` runs the model-provenance audit and refuses missing raw responses, multi-record benchmark calls, non-model origins, or hash mismatches.

The pass audit emits either an internal unblinded operational queue or a blinded benchmark queue. Every disagreement and every unresolved row requires human review. New pass outputs use `screening-decision-v1.4.schema.json`; earlier files are migration evidence and cannot be relabeled as model output. After human review and reconciliation audits succeed, register bundles and close the run.

## Retrieval and full text

- Log attempts using `retrieval-attempt.schema.json`.
- Close report retrieval using `retrieval-closure.schema.json`.
- Run `audit_retrieval.py` before E08 assignment.
- Record full-text decisions using `fulltext-decision.schema.json`.
- Record study linkage using `report-study-linkage.schema.json`.
- Run `audit_fulltext_transparency.py` and `audit_report_study_linkage.py` before Gate 4.
- Crosswalk the included-study lists of all eligible prior reviews using `prior-review-crosswalk.schema.json`.
- Run `audit_citation_search.py --plan searches/citation_search/citation-search-plan.json --runs searches/citation_search/citation-search-runs.jsonl --crosswalk searches/citation_search/prior-review-crosswalk.jsonl --master-records searches/all-records.jsonl --prisma-state reporting/prisma/prisma-state.json --out-dir searches/citation_search/audit`.
- A missing, unprocessed, or unresolved prior-review citation blocks Gate 4 unless a dated PI exception is recorded.

## Extraction

Store outcome rows as JSONL conforming to `extraction-cell.schema.json`; include a concise source passage, location, observation mode, and human quote verification; run `audit_extraction.py` before analysis-ready freeze. Topic-specific statistical code remains separate from the generic workflow audit.

## PRISMA

Construct the dual-pathway count state using `prisma-state.schema.json`, preserving databases/registers separately from other methods such as citation searching. Run `build_prisma.py`; it writes validation JSON, counts JSON, Mermaid, and SVG only when all equations reconcile.
