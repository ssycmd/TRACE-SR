## v1.8.0 - 2026-11-01

Intentional Stage4 and Stage5 source-control update; preserve Stage1-3. PubMed/publisher coverage, per-document identity, full-text disposition with independent context tags, verbatim reference lookup, mandatory supplement search/review, ID-bound analysis sources and scoped exceptions. Stage4/context schema migration is explicit; old frozen cases remain unchanged.

## v1.7.1 - 2026-11-01

Concurrent additional-method question; explicit no/handoff/deferred decisions; source-linked advanced analysis plan JSON/Markdown/HTML; integrity checks and Stage6 export. No advanced fitting. Stage1-4 unchanged.

## v1.7.0 - 2026-10-31

Integrated ordered Stage5-6 controller; hash-bound batch/source/calculation/gate decisions; production/review/simulation separation; exact source datasets, MA/forests or no-analysis handoff; outcome-specific GRADE/SoF and Stage6exports. Upstream Stage1-4 unchanged.

## v1.6.1 — 2026-10-31

Executable basic pairwise MA (R/metafor); corrected analysis-ready freeze; publication-first narrative/Table 1 numeric source audit and disjoint participant-set checks. Stage 1–4 unchanged.

## v1.6.0 — 2026-10-31

SR-first reporting profiles and checklist/location validation; source statistic audit; bounded MA capability disclosure and researcher handoff. Only Stage 5–6 routing changed; all Stage 1–4 files/sections protected against v1.5.1.

# Changelog

## 1.5.1 — 2026-10-10

- Blocked article-type routing when a claimed `structured`, `title_explicit`, or `abstract_only` evidence strength lacks an exact anchor in the corresponding source field.
- Required human review whenever an exclusion or citation-context route conflicts with any recorded material primary-trial signal.
- Added regression tests for source-strength coherence and single-signal conflicts.

## 1.5.0 — 2026-10-10

- Required actual one-record LLM inference for Stage 3 runs described as model-assisted.
- Restricted deterministic adapters to request preparation, transport, schema validation, evidence-offset verification, and audit; they cannot make terminal scientific decisions.
- Added immutable model-request files, raw-response archives, per-record inference-event provenance, request/response hashes, and a blocking provenance audit.
- Added screening-decision schema v1.4 and prohibited relabeling deterministic v1.4 outputs as model results.
- Required single-A1, single-A2, and dual-pass ablation arms to reuse the same independently frozen A1 and A2 outputs.
- Added explicit semantic-scope checks for background conditions, safety outcomes, negation, exclusion criteria, prior indications, and rescue treatment.

## 1.4.0 — 2026-10-09

- Added evidence-strength classification for design and report-type routing, including runtime-emitted conflicts.
- Prohibited abstract-only lexical matches such as `per protocol` from silently producing terminal exclusion or citation-context routing.
- Added a primary-trial-signal conflict safeguard, structurally distinct A1/A2 article-type evaluation, and a P1/P2/P3 human-review queue for risky exclusion/context proposals.
- Added reproducible consensus citation-context sampling alongside consensus-exclusion sampling.
- Updated Stage 3 schemas, audits, documentation, regression tests, and package integrity metadata.

## 1.3.0 — 2026-10-04

- Replaced the automatic primary-plus-supplemental database-search pattern with one logical primary strategy per review.
- Added a single PI adjustment prompt covering whether changes are needed, how to change the strategy, and which P, I/E, C, O, design/time/setting, or other blocks to include.
- Made acceptance of the system proposal the default when no adjustment is requested; requested changes revise the same strategy rather than create parallel variants.
- Required exactly one primary translation and one execution per database/platform/source, while preserving citation searching as a separately logged omission-checking method.
- Updated schemas, templates, audits, regression tests, bilingual documentation, manifests, and package metadata for the single-primary strategy contract.

## 1.2.0 — 2026-09-28

- Added a validated `stage2-handoff.json` and human-readable Gate 1-to-Stage 2 transition brief.
- Added PI-selectable PICO/PECO search blocks, a term-candidate provenance ledger, fixed vocabulary-expansion order, PRESS-style peer review, and per-database sentinel-study validation.
- Replaced pairwise-only deduplication with transitive exact-report clusters, whole-cluster human canonical selection, fixed-point residual-duplicate auditing, and explicit retention of same-study distinct reports.
- Added `operational_unblinded` screening review as the default for real reviews and retained `benchmark_blinded` for validation experiments.
- Upgraded A1/A2 output to criterion-level, multi-anchor evidence with exact title/abstract character offsets and true source-field attribution.
- Added a controlled `unresolved_retrieve` taxonomy requiring two plausible interpretations, consequence, and named resolution target.
- Added closed-world article-type rules so explicit ineligible report types are hard exclusions and cannot be rescued by A2 unless the source metadata itself conflicts.
- Added migration tooling that converts only verifiable legacy evidence and flags unsupported legacy rows instead of fabricating provenance.
- Expanded bilingual documentation, regression fixtures, and package verification for the new contracts.

## 1.1.0 — 2026-09-27

- Made prior-review reference-list checking mandatory when an eligible overlapping review exists; documented human-verified N/A when none exists.
- Added versioned citation-search plans, run records, hashed source snapshots, and addendum batches for reviews discovered after the initial search.
- Added a prior-review included-study crosswalk and omission audit that blocks Gate 4 on unexplained missing or unresolved studies.
- Added master-corpus provenance and PRISMA other-methods reconciliation for citation-search candidates.
- Added schemas, templates, audit automation, regression tests, bilingual guidance, and a synthetic citation-search demonstration.

## 1.0.0 — 2026-09-26

- Added standardized, stateful Gate 1 questionnaire and immutable approval package.
- Added database-specific search-plan freeze and execution audits.
- Added non-destructive, human-confirmed deduplication.
- Added isolated A1/A2 title/abstract screening with exact source anchors.
- Added mandatory human disagreement adjudication and consensus-exclusion sampling.
- Added criterion-level full-text transparency and report-to-study linkage audits.
- Added human-verified extraction-cell audit and PRISMA generation.
- Added explicit human–AI responsibility matrix and verified handoff boundary.
- Added bilingual installation and use documentation.
