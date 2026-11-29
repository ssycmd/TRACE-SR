# Migration from v1.1 to v1.2

## Boundary

Do not alter a frozen v1.1 run. Preserve it as the source record, create a new v1.2 run directory, and record the source run ID, source hashes, migration date, operator, and migration-script version.

## Gate 1 and Stage 2

1. Regenerate the Gate 1 transition artifacts from the approved specification:
   - `gate1-to-stage2-brief.md`
   - `stage2-handoff.json`
2. Confirm that no scientific criterion changed. If it did, create a dated protocol amendment rather than calling the change a migration.
3. Create and human-review:
   - `search-block-selection.json`
   - `term-candidate-ledger.jsonl`
   - `search-peer-review.jsonl`
   - `sentinel-validation.jsonl`
4. Do not claim that an old search was prospectively validated. Label retrospective reconstruction and validation dates explicitly.

## Deduplication

1. Preserve all raw records and prior pair decisions.
2. Rebuild confirmed exact-report relationships as connected components with `build_dedup_clusters.py`.
3. Obtain one human canonical-record decision for every whole cluster.
4. Classify abstract/full report, protocol/results, interim/final, and secondary-analysis relationships as `same_study_distinct_report`, not exact duplicates.
5. Run the fixed-point audit. Resolve any residual exact DOI, PMID, or title/year duplicates before Gate 2 closes.

## Screening

Use `migrate_screening_v1_1_to_v1_2.py` only as a provenance-preserving converter. It may create a v1.2 evidence anchor only when the legacy quoted text can be found exactly in the declared title or abstract. It must not infer a location from a rationale or label every record as `title`.

Rows without verifiable source text are flagged for human review and remain non-freezable. Re-screening is required when a criterion-level decision cannot be reconstructed from the retained source record.

For ordinary reviews, set `review_mode` to `operational_unblinded`. Use `benchmark_blinded` only when a registered validation design requires human reviewers to remain blind to AI outputs.

## Closed-world report types

If Gate 1 lists eligible report or study types, the v1.2 rulebook must contain a complementary hard-exclusion rule for every other type. Set `a2_rescue_allowed` to `false`. A rescue is permitted only when source fields genuinely conflict about the report type; vague relevance is insufficient.

## Validation

After migration:

1. Run the Gate 1, search-design, search-run, deduplication, Stage 3, human-review, full-text, extraction, citation-search, and PRISMA audits applicable to the project.
2. Record all failures and human corrections; do not silently patch frozen outputs.
3. Freeze and hash the new v1.2 artifacts only after every blocking audit passes.
4. Retain the v1.1 package and its hashes for reproducibility.
