# Data contract

## Stable identifiers

- Assign every search record a stable `Record_ID`.
- Assign every report a `Report_ID` and every underlying study/cohort a `Study_ID`.
- Preserve all source database IDs and duplicate links.
- Preserve all imported raw records. Suspected duplicates are candidate links until a human reviewer confirms them; confirmed duplicates are linked to a canonical record rather than deleted.
- Record an `Identity_status` (`locked`, `probable`, `unresolved`) and the identifiers/evidence used. An unresolved identity cannot support final eligibility or extraction.
- Store report-to-study relationships using `report-study-linkage.schema.json`; run `audit_report_study_linkage.py` before Gate 4 closes. Outcome-specific source priority and cohort-overlap disposition must be explicit.

## Minimum screening fields

`Record_ID`, title, authors, year, DOI, PMID, registry ID, source database, source query/date, title/abstract decision, full-text status, full-text decision, primary reason, exclusion code, reviewer, verification status, source URL, local path, audit note.

For new dual-pass title/abstract screening, each pass must satisfy `screening-decision-v1.4.schema.json`, including stable input hash, pass/run ID, criterion-level rule assessments, every field checked, all material short passages with true field and exact character offsets, concise audit rationale, confidence, prompt/model/runtime provenance, linked model request and raw-response hashes, rulebook version/hash, visibility, reference-answer state, timestamp, and verification status. Earlier decision schemas are migration-only.

## Discovery provenance

Every record discovered by prior-review reference checking or cited-by searching must store `discovery_method`, `seed_review_id`, `citation_search_run_id`, `addendum_batch_id`, and the raw source-snapshot hash. Citation-search records enter the same master corpus, receive human-reviewed deduplication, and follow the unchanged frozen eligibility rulebook. They are not manual-rescue exceptions.

For development, audit, or benchmark work also store: `first_detected_by`,
`detection_stage`, `manual_rescue_before_two_pass`, `two_pass_recovered`, and
`benchmark_role`. Recommended `benchmark_role` values include
`development_positive_recovery`, `reconciliation_false_negative`,
`identity_error`, `retrieval_error`, and `not_applicable`. Later AI recovery does
not erase earlier PI/manual discovery.

## Retrieval states

Use: `retrieved_complete`, `retrieved_incomplete`, `not_retrieved`, `no_publication_found`, `duplicate_report`, `pending_PI`.

Do not encode scientific eligibility in a retrieval field. `E08` means report not retrieved and remains separate from scientific exclusions.

Each individual retrieval attempt must conform to `retrieval-attempt.schema.json`; each report-level closure must conform to `retrieval-closure.schema.json`. Before assigning E08, run `audit_retrieval.py` and require either exhausted prespecified routes without an unresolved retryable failure or an explicit PI closure statement.

## Minimum study extraction

- Citation, country, centers, design, recruitment dates, prospective/randomized/blinded status.
- Population definition, seizure-naïve definition, tumor histology/grade/location, surgery type, age scope.
- Intervention/comparator details, dose, route, timing, duration, taper, adherence, crossover and cointerventions.
- Outcome definition, analysis population, time window, events/denominators or effect/CI, adjustment, missingness and source location.
- Funding, conflicts, registration, duplicate cohort link and evidence role.

Each outcome extraction row must conform to `extraction-cell.schema.json`. Run `audit_extraction.py` before analysis-ready freeze; every analysis-ready value requires a human-verified source passage and location, calculated or digitized values require formula and inputs, and dependent effects require an explicit dependence group and handling method.

## Evidence roles

Use explicit values: `primary_quantitative`, `secondary_quantitative`, `sensitivity_only`, `qualitative_only`, `contextual`, `excluded`, `retrieval_unresolved`.

## Validation invariants

- PRISMA source counts conform to `prisma-state.schema.json`; `build_prisma.py` blocks diagram generation until all identification, screening, retrieval, exclusion, report, and study equations reconcile.

- `screened = excluded_before_retrieval + sought` within each source pathway.
- `sought = not_retrieved + assessed`.
- `assessed = scientifically_excluded + included_reports`.
- Exclusion-code totals equal scientific exclusions; E08 is not included in that sum.
- A study contributes no more than one effect to the same pooled estimand unless dependence is modeled.
- Every numeric result traces to an extraction cell and source location.
- Every final full-text include/exclude decision traces to a hashed source document and at least one criterion-linked page/table/figure/section anchor. OCR used for final decisions is verified.
- Every final full-text include/exclude decision contains one assessment for every rule listed in `rules_assessed`; each substantive `met`, `not_met`, or `unclear` judgment includes a concise source passage and exact location. A final inclusion has no failed or unresolved applicable criterion, and the primary exclusion rule is explicitly `not_met`.
- Within each identification pathway, imported raw-export counts reconcile to parsed records and deduplication links.
- Each planned database translation traces to a PI-approved block selection, human-reviewed term ledger, complete PRESS-style checklist, prespecified sentinel validation, frozen query hash, execution log, and raw-export hash; deviations are dated and approved.
- Every generated duplicate pair has a human classification before clustering. Every transitive exact-report cluster has one human-selected canonical record. Same-study distinct reports remain separate Report_IDs. A fixed-point audit finds no residual strong exact-report duplicate; raw imports remain immutable.
- Every included report has exactly one linked study ID; companion reports may share a study ID but cannot be double counted.
- Title/abstract dual-pass outputs are frozen separately, with disagreements explicitly reconciled.
- Before reconciliation, `audit_screening_transparency.py` confirms identity with the frozen corpus and input hashes, valid approved rule IDs, exact field-offset anchors, complete criterion coverage, A2 information isolation, hard-exclusion behavior, complete provenance, and sealed reference answers.
- Every A1/A2 disagreement and every unresolved row has a human adjudication record. Operational reviews expose frozen A1/A2 outputs; benchmark reviews preserve human blinding. The declared mode is immutable within a Stage 3 run.
- Before candidate-set freeze, `sample_consensus_exclusions.py` creates a reproducible rule-stratified human-audit sample from `exclude/exclude` records. The seed, frame, selected IDs, and rule coverage are immutable audit artifacts.
- `audit_human_screening_review.py` confirms complete disagreement adjudication and sample review. A rescued consensus exclusion triggers documented remediation of the implicated rule/error stratum; benchmark passes remain frozen and the miss remains in performance estimates.
- Reconciliation has a separate immutable file containing the protocol criterion,
  stage-appropriate evidence, decision (`retrieve`, `exclude`, or
  `unresolved_retrieve`), adjudicator, date, confidence, and the pass decision(s)
  overturned. Reconciliation does not overwrite either pass file.
- A `retrieve/retrieve` consensus is retrieval-locked. It cannot transition to a
  title/abstract scientific exclusion. Deterministic secondary-source routing to
  `citation_context` and proven duplicate/companion linkage are the only permitted
  non-retrieval administrative transitions.
- Before reconciliation freeze, a machine-readable transition audit confirms:
  identical unique identifier sets across both pass files and reconciliation;
  zero `retrieve/retrieve -> exclude` transitions; complete adjudication evidence
  for disagreement exclusions; and equality between the reconciled retrieval set
  and the downstream retrieval inventory. Any unresolved hard flag blocks freeze
  unless the PI signs a dated, versioned exception.
- A record frozen as sought for retrieval cannot later be reclassified as a
  title/abstract exclusion for workload control. Proven duplicate or identity
  corrections require an audit entry and regenerated PRISMA counts.
- Secondary reviews, guidelines, protocols, and registry records are stored in a
  distinct `citation_context` table and are not counted as primary included
  studies or pooled effects.
- Each human-verified eligible systematic review in `citation_context` appears in the citation-search plan or a versioned addendum. Every required seed/method pair has a human-verified run and hashed source snapshot.
- Every candidate discovered through prior-review reference checking appears in the master corpus, and PRISMA `other_methods.source_counts` reconciles to the unique citation-search candidate count.
- Every study/report listed as included by an eligible seed review has one crosswalk disposition: matched and included, scientifically excluded with a valid rule, duplicate/companion linked, out of scope, or a dated PI exception. An unexplained `not_found` or unresolved row blocks Gate 4.
- For benchmark/retest work, reference decisions remain sealed until the retest decision file is hashed.
- Workflow rules learned from a development benchmark are versioned and evaluated
  on held-out data or a separate validation review; the active benchmark is not
  repeatedly tuned against its reference answer.
