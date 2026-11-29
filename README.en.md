# Human–AI SRMA Workflow v1.8.0: English User Guide

> v1.8.0 intentionally updates Stage4 and Stage5 source controls: PubMed-first retrieval, immutable candidate accounting, per-download identity links, no primary Stage4 citation_context, verbatim-reference lookup and mandatory supplement search/review. Stage1-3 are unchanged. Earlier notes about Stage1-4 preservation describe earlier releases only. See RELEASE_NOTES_v1.8.0.zh-TW.md and references/stage45-source-controls.md in the pipeline skill.

> v1.7.0 integrates ordered Stage5-6 execution, batch review, independent approval dimensions, explicit production/review/simulation modes, source audit, pairwise models/forests, GRADE/SoF and checklist handoff. Stage1-4 are unchanged. See [release notes](RELEASE_NOTES_v1.7.0.zh-TW.md) and the [controller contract](skills/systematic-review-pipeline/references/stage56-workflow-contract.md).

> v1.6.1 adds an executable, numerically validated basic pairwise R/metafor runner, corrected analysis-ready freeze checks, and publication-first text/Table 1 extraction reconciliation. See [v1.6.1 release notes](RELEASE_NOTES_v1.6.1.zh-TW.md). Stage 1–4 remain v1.5.1.

> v1.6.0: SR-first Stage 5–6 update; Stage 1–4 preserved from v1.5.1. See [release notes](RELEASE_NOTES_v1.6.0.zh-TW.md) for reporting profiles, supported item indexes, extension import requirements, statistic annotations and bounded MA handoff. v1.6.0 had no executable MA backend; v1.6.1 adds the bounded external R/metafor runner.

## 1. Purpose

This package provides a PI-gated systematic review and meta-analysis workflow for Codex. It separates the review into six approval gates and preserves provenance for search design, screening, full-text eligibility, extraction, synthesis, reporting, and handoff.

It contains two coordinated skills:

1. `systematic-review-question-refiner`
   - Administers a standardized Gate 1 questionnaire.
   - Produces an operational PICO/PECO, a closed-world eligibility rulebook, a machine-readable Gate 1 specification, and a hashed Stage 2 handoff.
   - Presents no more than 5–8 unresolved decisions at a time.
   - Requires explicit PI approval before freezing the specification.
2. `systematic-review-pipeline`
   - Proposes one primary search strategy, asks whether the PI wants adjustments and which PICO/PECO elements to include, then records the final blocks, terms, sources, decisions, and rationales.
   - Requires PRESS-style review and sentinel-study validation before database-specific search syntax can freeze.
   - Builds transitive exact-report duplicate clusters but never deletes automatically; humans classify candidate pairs and choose one canonical record for each confirmed cluster.
   - Runs information-isolated A1 and A2 title/abstract passes, each with criterion-level decisions and exact title/abstract character anchors.
   - Requires an auditable prior-review reference check when an eligible overlapping review exists, with citation-search addenda for later seed reviews and a study-level omission crosswalk.
   - In ordinary reviews, reveals frozen A1/A2 decisions and rationales to the human reviewer (`operational_unblinded`); validation studies may use `benchmark_blinded`.
   - Requires human adjudication of every disagreement, unresolved record, or risky article-type route, plus human sampling of consensus exclusions and consensus citation-context records.
   - Supports full-text eligibility, report-to-study linkage, extraction, synthesis, PRISMA reporting, and verified manuscript handoff.
   - Requires rule IDs, all material short source quotations, exact source locations, and human-verification status for material judgments.

## 1.1 What changed in v1.5.0

Stage 3 model-assisted screening now requires one complete record per inference in benchmark runs, retained raw structured responses, per-record inference events, and validated request/response hashes. Deterministic adapters may prepare requests, validate schemas and evidence offsets, and run audits; they cannot make terminal scientific decisions or be labeled as model output. Single-A1, single-A2, and dual-pass arms reuse the same frozen A1 and A2 outputs.

### Earlier v1.4.0 changes

Stage 3 now distinguishes structured/title-explicit article-type evidence from abstract-only wording. Abstract-only and conflicting routes, plus exclusion/context proposals that coexist with primary-trial signals, require human review. Consensus citation-context records receive a separate reproducible sample audit.

## 1.2 What changed in v1.3.0

- An ordinary review now has one logical primary database-search strategy only. The workflow no longer generates or executes a paired supplemental precise query by default.
- The workflow shows its proposed primary strategy and asks once whether adjustment is needed, how it should change, and which P, I/E, C, O, design/time/setting, or other elements should be included.
- If no adjustment is requested, the proposed strategy becomes final. If an adjustment is requested, the same strategy is revised rather than multiplied into parallel variants.
- The one approved strategy is translated once per database/platform. Citation searching remains a separately logged omission-checking method rather than a second database-search strategy.

## 1.2 Earlier v1.2.0 changes

- Gate 1 now ends with both `gate1-to-stage2-brief.md` and `stage2-handoff.json`; Stage 2 refuses a mismatched hash.
- Search design now uses `search-block-selection.json`, `term-candidate-ledger.jsonl`, `search-peer-review.jsonl`, and `sentinel-validation.jsonl`.
- Deduplication now resolves connected clusters, including three or more copies of one report, and retains conference abstract/full report or protocol/results pairs as linked reports rather than duplicates.
- Screening decisions use schema 1.2 and support multiple evidence anchors. `unresolved_retrieve` is restricted to named ambiguity types and is not a substitute for weak evidence.
- Explicit article-type eligibility is converted into closed-world hard exclusions. A2 cannot rescue a clearly ineligible editorial, case report, protocol, or other report type unless the source metadata conflicts.

## 2. Requirements

- Codex or another environment compatible with Agent Skills.
- Python 3.9 or later.
- Read/write access to a local project directory.
- Browser, database subscriptions, institutional access, and lawful full-text access when retrieval is required.
- The bundled audit scripts use only the Python standard library.

## 3. Verify the package before installation

After extraction, run this command from the `human-ai-srma-workflow` directory:

```bash
python3 scripts/verify_bundle.py
```

The verifier checks:

- required skills, schemas, scripts, and templates;
- every file listed in `SHA256SUMS`;
- the bundled regression tests for both skills.

To verify files without running tests:

```bash
python3 scripts/verify_bundle.py --skip-tests
```

## 4. Installation A: safe direct skill installation

Preview without writing:

```bash
python3 scripts/install_skills.py --dry-run
```

Install to the default `~/.codex/skills/` directory:

```bash
python3 scripts/install_skills.py
```

The installer refuses to overwrite an existing skill. To perform an intentional update:

```bash
python3 scripts/install_skills.py --replace
```

Replacement creates a timestamped backup before copying the new version.

To use a different skills directory:

```bash
python3 scripts/install_skills.py --target /absolute/path/to/skills
```

Restart Codex after installation. Test discovery in a new task:

```text
Use $systematic-review-question-refiner to operationalize a new biomedical review question.
```

or:

```text
Use $systematic-review-pipeline to continue my review from an approved Gate 1 package.
```

## 5. Installation B: install as a Codex plugin

The complete `human-ai-srma-workflow` directory is a plugin source. Copy it to:

```text
~/.codex/plugins/human-ai-srma-workflow/
```

To expose it through the personal Plugins Directory, merge the entry in `marketplace-entry.example.json` into:

```text
~/.agents/plugins/marketplace.json
```

Do not replace an existing marketplace file; merge only the new `plugins[]` entry. Restart Codex and install or enable the plugin from the Plugins Directory.

## 6. First use

### Starting a new topic

1. Give Codex the initial review topic.
2. Invoke `systematic-review-question-refiner`.
3. Answer the Gate 1 questionnaire in batches.
4. Review the complete PICO/PECO, estimand, time windows, eligibility criteria, design strata, nonpooling rules, and human responsibilities.
5. Approve only when correct, using an explicit statement such as `Approve Gate 1 v1.0`.
6. Inspect the transition brief and verify the `stage2-handoff.json` hash.
7. After Gate 1 freezes and verifies successfully, continue to Stage 2 with `systematic-review-pipeline`.

### Designing the search in v1.3 and later

1. The workflow drafts one sensitivity-oriented logical primary strategy and identifies its proposed P, I/E, C, O, design/time/setting, and other blocks.
2. It asks: “Does this search strategy need adjustment? If yes, how should it change, and which framework elements should be included?”
3. If the PI requests no change, the proposal becomes final. If the PI requests a change, the same strategy is revised; no supplemental precise variant is generated.
4. Terms expand in this fixed order: Gate 1 seeds, controlled vocabulary, acronyms, spelling variants, class members, sentinel terminology, prior-review terminology, and peer-review additions.
5. A human accepts, rejects, or defers every candidate term. A deferred or unreviewed term blocks freeze.
6. The single logical strategy is translated once per database/platform. Each translation receives a PRESS-style checklist and prespecified sentinel-study validation.
7. Each database executes only its one frozen primary translation. Citation searching remains a separate omission-checking module.
8. Search ablation is reserved for validation experiments unless prospectively included in the protocol.

### Deduplication in v1.2.0

1. Generate candidate pairs; do not delete records.
2. Humans label pairs as exact duplicate, same-study distinct report, not duplicate, or uncertain.
3. Exact-duplicate edges are converted into connected clusters, so four copies of one report become one four-record cluster rather than two residual pairs.
4. A human chooses the canonical record for the entire cluster.
5. The fixed-point audit blocks Gate 2 if strong residual DOI, PMID, or title/year duplicates remain.
6. Same-study distinct reports are retained with separate `Report_ID`s and linked later through a shared `Study_ID`.

### Screening in v1.2.0

Prepare Stage 3 with:

```bash
python3 skills/systematic-review-pipeline/scripts/run_stage3.py prepare \
  /absolute/path/to/project \
  --run-id screening-v1 \
  --topic-id topic-001 \
  --review-mode operational_unblinded \
  --corpus /absolute/path/to/corpus.jsonl \
  --rulebook /absolute/path/to/eligibility-rulebook.json \
  --a1-prompt /absolute/path/to/a1-prompt.md \
  --a2-prompt /absolute/path/to/a2-prompt.md \
  --reference-answer-state not_available
```

Use `benchmark_blinded` only when a validation protocol requires an independent human reference answer. In either mode, A1 and A2 are frozen before human review and cannot see each other's outputs.

### Continuing an existing review

Provide, when available:

- the approved protocol or PROSPERO information;
- the Gate 1 specification and eligibility rulebook;
- raw database exports;
- current screening and retrieval state;
- unresolved access or human-adjudication items.

The workflow first determines the valid current gate; it does not jump directly to analysis.

## 7. The six gates

| Gate | Required human/PI confirmation |
|---|---|
| Gate 1 | Complete, versioned review question and eligibility rulebook |
| Gate 2 | Search syntax, prior-review citation-search plan, run audits, access limitations, and human-reviewed deduplication |
| Gate 3 | A1/A2 results, all adjudications, consensus-exclusion audit, and full-text candidate set |
| Gate 4 | Retrieval closure, unresolved reports, final eligibility, report-study linkage, and prior-review omission audit |
| Gate 5 | Evidence roles, extracted values, RoB, estimands, and analysis hierarchy |
| Gate 6 | PRISMA/reporting package and acknowledged destination handoff |

## 8. Responsibilities that remain human

- Approve Gate 1 and every subsequent gate.
- Select the query blocks and peer-review every final search query and term disposition.
- Confirm sentinel studies and any dated exception.
- Confirm eligible seed reviews, citation-search closure, and each prior-review crosswalk disposition.
- Decide every candidate duplicate pair and canonical record for each confirmed cluster.
- Adjudicate every A1/A2 disagreement and every `unresolved_retrieve` record using the unblinded queue for ordinary reviews.
- Audit samples of consensus exclusions and consensus citation-context records, and adjudicate every risky article-type route.
- Verify final full-text inclusion and exclusion.
- Verify analysis-ready extraction cells and important risk-of-bias judgments.
- Approve statistical estimands, models, and clinical interpretation.

AI can prepare records, propose provisional judgments, and execute deterministic audits. An audit pass establishes structural completeness, provenance, hashes, and valid transitions; it does not prove that a medical judgment is correct.

## 9. What the package does not transfer

- Database subscriptions or institutional credentials.
- Embase, Web of Science, Scopus, or similar licenses.
- Browser cookies, login sessions, or profiles.
- API keys.
- Copyrighted full-text PDFs.
- Real review projects or patient-level data.
- Identical model output across future model versions.

For maximum reproducibility, record the Codex version, model, reasoning effort, prompts, skill version, search dates, database platforms, and frozen artifact hashes.

## 10. Updating and recovery

- Never modify a frozen review version in place.
- Publish workflow updates as a new semantic version such as `1.2.1` or `1.3.0`.
- Confirm the backup path before using `--replace`.
- Record substantive in-review eligibility changes as dated amendments; do not silently rewrite prior rules.
- Benchmark freezes in the reproducibility package are validation artifacts and must not be edited as the active skill.

## 11. Security and licensing

The PI should select a formal software/documentation license before public distribution. Version 1.0.0 intentionally does not choose an open-source license on the PI's behalf. Never place credentials, cookies, API keys, restricted full text, or patient data in a public archive.

## 12. Troubleshooting

- **Skill not discovered:** confirm that the folder name matches the `name` in `SKILL.md`, restart Codex, and open a new task.
- **Installer reports an existing target:** compare versions first; use `--replace` only for an intentional update.
- **Checksum failure:** obtain a clean copy of the release; do not ignore a mismatch.
- **Search plan will not freeze:** resolve every term-ledger decision, complete PRESS rows, verify all prespecified sentinels, and confirm the Stage 2 handoff hash.
- **Deduplication still leaves copies:** review the whole connected cluster and run the fixed-point audit; do not resolve only adjacent pairs.
- **Stage 3 will not freeze:** complete all disagreement/unresolved/article-type-risk adjudications and both consensus-exclusion and citation-context sample audits.
- **A2 retrieved a clearly ineligible article type:** confirm that the rulebook contains a closed-world hard-exclusion rule; rescue is allowed only when article-type evidence conflicts.
- **Legacy evidence says only `title`:** run the v1.1-to-v1.2 migration utility. It will preserve exact verifiable text and flag unsupported rows for review rather than inventing offsets.
- **Citation-search audit fails:** confirm every eligible seed review has a human-verified reference-list run, every discovered candidate entered the master corpus, and every prior-review study has a resolved crosswalk disposition or dated PI exception.
- **Full text remains unavailable:** retain it as unresolved/nonretrieved; do not retroactively convert it to a title/abstract exclusion to reduce workload.
- **Few studies enter pooling:** inspect evidence role, design stratum, estimand, time window, and comparator compatibility; do not force pooling to increase k.


> v1.7.1 adds concurrent additional-method decisions and source-linked NMA/IPD/other-method handoff plans, without advanced execution. See RELEASE_NOTES_v1.7.1.zh-TW.md.
