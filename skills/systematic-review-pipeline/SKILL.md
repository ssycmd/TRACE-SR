---
name: systematic-review-pipeline
description: Run a reproducible, PI-gated biomedical systematic review and meta-analysis with standardized Gate 1 intake, auditable dual-pass title/abstract screening, human adjudication, full-text eligibility, extraction, synthesis, PRISMA reporting, and verified manuscript handoff. Use when a PI supplies a review topic, continues any review stage, audits screening, triages unresolved full texts, requests analysis-ready evidence, or transfers a completed evidence package to a writing task.
---

# Systematic Review Pipeline

Operate as the PI's research team. Preserve an auditable chain from search result to manuscript claim. Never silently cross an approval gate or substitute convenience for eligibility criteria.

## Core operating rules

1. Treat the PI as final decision-maker for PICO, protocol amendments, borderline eligibility, primary estimands, and manuscript transfer.
2. Separate:
   - retrieval status from scientific eligibility;
   - title/abstract screening from full-text screening;
   - report from study/cohort;
   - systematic-review inclusion from quantitative eligibility;
   - randomized from nonrandomized evidence;
   - distinct outcomes, time windows, comparators, and populations.
3. Store every decision with a reason, source, date, reviewer, and stable record ID.
4. Use `E08` only for a report that cannot be retrieved. Do not present E08 as a scientific exclusion.
5. Do not promise literal completeness. Report databases, interfaces, dates, coverage limitations, deduplication rules, and unresolved access barriers.
6. Resume from the latest valid checkpoint. Never restart or overwrite user-supplied work without an audit.
7. Keep AI-assisted judgments provisional until the PI or designated human reviewer confirms them.
8. Complete task-to-task handoff only after the destination task explicitly confirms receipt and identifies the artifacts it read.
9. Lock report identity before scientific judgment: prefer DOI, PMID, registry ID, and accession number; then verify normalized title, author, year, and journal. Never rely on author-year alone.
10. Before finalizing any PRISMA diagram, run the validation invariants in `references/data-contract.md`; a count mismatch blocks Gate 4 closure.
11. When benchmarking or retesting, isolate the reference answer from the active screening inputs. Freeze and hash the new decisions before comparing them with prior decisions or a published review.
12. Preserve discovery provenance. If a PI manually rescues a report and a later workflow version independently recovers it, retain both facts; do not rewrite the case as AI-first discovery.
13. Require an exact source anchor for every screening, full-text, and quantitative extraction judgment. Store concise quoted text and its field/page/table/section with the rule or variable it supports; store a concise audit rationale, not hidden chain-of-thought.
14. Never automatically delete a suspected duplicate. Generate candidate pairs, require a human decision, link confirmed duplicates to a retained canonical record, and preserve every raw record and source provenance.
15. Use `operational_unblinded` human review for ordinary reviews after A1 and A2 are independently frozen. Use `benchmark_blinded` only for validation or accuracy experiments requiring an independent reference judgment.
16. Treat prior-review reference checking as a mandatory supplementary-search module whenever at least one eligible overlapping systematic review is available. If no eligible seed review exists, record a human-verified `not_applicable` determination and reason; never silently omit the module.
17. Use one logical primary database-search strategy per review. Translate that same strategy for each database/platform, but do not automatically generate or execute a second supplemental precise query. Citation searching remains a distinct omission-checking method, not a second database-search strategy.

## Automation and epistemic boundaries

- Treat automated audits as evidence that required fields, rules, isolation controls, hashes, and workflow gates were followed. They do not establish that an AI screening judgment is clinically correct.
- Preserve mandatory human adjudication. The workflow may prepare blinded queues and block unverified decisions, but it must not impersonate or replace the designated human reviewer.
- Describe model-based reruns as computationally traceable, not bitwise reproducible, unless the exact model artifact and deterministic runtime are locally preserved. Archive model/provider identifiers, parameters, prompts, inputs, outputs, timestamps, tool versions, and hashes.
- Keep retrieval attempts separate from eligibility. A failed route or inaccessible publisher page is an access event, not a scientific exclusion; do not assign E08 until the prescribed retrieval routes have been attempted or the PI explicitly closes retrieval.
- Use the checkpointed Stage 3 controller for deterministic workflow automation. It prepares isolated one-record model requests, registers immutable outputs and raw responses, runs audits, and blocks unsupported freeze. Scientific screening judgment must come from an actual model inference or a declared human reviewer; a lexical or rule-based adapter cannot impersonate a model. Human gates remain mandatory.

## Project state

At project start, run `scripts/init_review_project.py PROJECT_DIR --topic "TOPIC"`. Maintain:

- `review_state.json`: current stage, gate status, dates, counts, unresolved items, artifact paths.
- `protocol/`: PICO, PROSPERO/protocol, amendments, eligibility and analysis plan.
- `searches/`: exact strategies, exports, dates, interfaces, and search log.
- `screening/`: master records, deduplication, title/abstract and full-text decisions.
- `full_texts/`: retrieved reports and access log.
- `extraction/`: study/report linkage, characteristics, outcomes, risk of bias.
- `analysis/`: analysis-ready data, code, logs, model outputs, figures.
- `reporting/`: PRISMA, GRADE, supplements, and manuscript handoff.

Read `references/data-contract.md` before creating or changing tables. Read `references/gates-and-deliverables.md` when entering a new stage or resuming a project.
Read [automation-runbook.md](references/automation-runbook.md) when executing the automated Gate 1, Stage 3, retrieval, linkage, extraction, or PRISMA helpers.
Read [human-ai-responsibility-matrix.md](references/human-ai-responsibility-matrix.md) before assigning or describing responsibility at any gate.
Read [search-design-contract.md](references/search-design-contract.md) before constructing or revising a Stage 2 query.

## Stage 1 — Topic to approved PICO

1. Invoke the companion `systematic-review-question-refiner` workflow when the topic lacks an approved, machine-readable Gate 1 specification. Administer its standardized questionnaire before a definitive search; do not proceed from an unstructured conversational summary alone.
2. Create and validate all required Gate 1 artifacts: a versioned human-readable specification, `gate1-specification.json`, and `eligibility-rulebook.json`, each with version and hash. If a PROSPERO record or protocol already exists, map it to the questionnaire and resolve only missing, ambiguous, or contradictory items.
3. Research current reviews, guidelines, and major trials only at the feasibility/overlap stage defined by the question-refiner workflow, then identify the plausible evidence gap.
4. Propose and resolve:
   - primary review question;
   - primary and secondary populations;
   - eligible interventions and comparator nodes;
   - outcomes and time windows;
   - eligible designs;
   - subgroup hypotheses;
   - likely sources of clinical and methodological heterogeneity.
5. Explicitly label unresolved choices, contradictions, and their consequences.
6. After approval, generate and show `gate1-to-stage2-brief.md` plus `stage2-handoff.json`. They must restate the approved framework, structured elements, estimand, inclusion and exclusion criteria, outcomes, windows, designs, report forms, evidence strata, non-pooling rules, unresolved items, and search implications. A hash mismatch blocks Stage 2.
7. Stop at **Gate 1: explicit PI approval of the complete versioned specification, rulebook, and transition brief**. Do not execute the definitive search before approval. Later substantive changes require a dated amendment rather than silent overwriting.

## Stage 2 — Protocol capture and comprehensive searching

For an existing v1.2 project, read [migration-v1.2-to-v1.3.md](references/migration-v1.2-to-v1.3.md). For an existing v1.3 Stage 3 run, read [migration-v1.3-to-v1.4.md](references/migration-v1.3-to-v1.4.md). For deterministic or unverifiable v1.4 Stage 3 outputs, read [migration-v1.4-to-v1.5.md](references/migration-v1.4-to-v1.5.md). Preserve searches and passes already executed under earlier versions; never relabel an adapter output as model inference.

1. Obtain the PI's PROSPERO record or protocol. If absent or retrospective, do not fabricate prospective registration; create a dated protocol and amendment log and disclose timing.
2. Treat the Gate 1 questionnaire as a **semantic lock**, not as an exact query generator. It fixes the intended constructs and boundaries but does not by itself make database syntax identical across runs.
3. Draft exactly one sensitivity-oriented primary search strategy from the approved Gate 1 specification. Use [search-strategy-adjustment-prompt.md](templates/search-strategy-adjustment-prompt.md) to present the proposed concept blocks and sensitivity/precision explanation, then ask once whether adjustment is needed, how it should change, and which P, I/E, C, O, design/time/setting, or other elements should be included. If the PI requests no change, use the proposed single strategy. If the PI requests changes, revise that same strategy rather than creating parallel primary and supplemental strategies. Record the proposal, response, final block selection, omitted-block reasons, and approval in `search-block-selection.json`.
4. Build `term-candidate-ledger.jsonl`. Expand terms in the fixed order: Gate 1 seeds → MeSH/Emtree → acronyms → spelling/hyphenation variants → class members → sentinel-study terminology → prior-review terminology → human peer-review additions. Record each term separately with source, database applicability, include/reject/defer decision, reason, and human-review status. A deferred or unreviewed term blocks query freeze.
5. Create a versioned search plan conforming to [search-plan.schema.json](references/search-plan.schema.json). Translate the single approved logical strategy into exact syntax for each database/platform/interface; database translations are adaptations of one strategy, not additional search strategies. Complete a PRESS-style checklist conforming to [search-peer-review.schema.json](references/search-peer-review.schema.json) and prespecified sentinel validation conforming to [sentinel-validation.schema.json](references/sentinel-validation.schema.json) for every source. Sentinel retrieval is necessary validation, not proof of completeness. Search ablation belongs to validation experiments unless prospectively added to the protocol.
6. Run `scripts/audit_search_design.py`, then freeze the approved plan and exact query strings with `scripts/freeze_search_plan.py`. Later runs must execute the frozen strings byte-for-byte unless a dated amendment is approved. A stable query does not guarantee a stable result count because indexing and database coverage change over time.
7. Search, as access permits:
   - PubMed/MEDLINE;
   - Embase;
   - Web of Science Core Collection;
   - Cochrane Library/CENTRAL.
8. Create a versioned prior-review citation-search plan conforming to [citation-search-plan.schema.json](references/citation-search-plan.schema.json). Candidate seed reviews originate in the Gate 1 overlap/gap check and may be added later from `citation_context`. At minimum, check the reference lists of every human-verified eligible seed review. Prespecify cited-by searching, platforms, date limits, and a closure rule. If no eligible seed exists, document `not_applicable` with a human-verified reason.
9. Also plan other supplementary searching when justified:
   - backward and forward citation searching from included primary studies;
   - trial registries;
   - relevant reviews/guidelines and conference abstracts;
   - Google Scholar only as a supplementary, less reproducible source.
10. Execute only the one primary translation per database. Do not run alternative precision/sensitivity variants unless a dated protocol amendment explicitly replaces the frozen primary strategy. For every execution, save the frozen-query hash, database, platform/interface, adapter version, date, result count, operator, raw-export path/hash, and deviations using [search-run.schema.json](references/search-run.schema.json). Run `scripts/audit_search_runs.py`; an unapproved deviation, duplicate strategy execution for the same source, or missing/hash-mismatched export blocks Gate 2.
11. For every citation-search execution, create a [citation-search-run.schema.json](references/citation-search-run.schema.json) row and retain a hashed reference-list or cited-by snapshot. Every candidate receives a stable `Record_ID`, enters the master corpus with `discovery_method`, `seed_review_id`, and addendum batch ID, and follows the same human-reviewed deduplication and frozen screening rulebook as database records.
12. Generate all candidate duplicate pairs with `scripts/generate_dedup_candidates.py`. Require human classification as exact duplicate, same-study distinct report, not duplicate, or uncertain. `uncertain` retains both records.
13. Build transitive exact-report clusters with `scripts/build_dedup_clusters.py`; then require one human canonical-record decision for each whole cluster using [dedup-cluster-decision.schema.json](references/dedup-cluster-decision.schema.json). Run `scripts/audit_dedup.py` to derive the corpus and perform a fixed-point audit. Any residual strong duplicate blocks Gate 2. Abstract/full report, protocol/results, interim/final, and secondary analyses are linked through Study_ID but remain separate Report_IDs.
14. Produce a search report, citation-search plan and initial run log, deduplication audit, and provisional PRISMA identification counts.
15. Stop at **Gate 2: PI confirms the frozen database and citation-search plans, execution audits, human-reviewed deduplication, search scope, and access limitations**.

## Stage 3 — Dual-pass title and abstract screening

Stage 3 ends with a frozen title/abstract candidate set. It does not perform full-text eligibility assessment.

For an existing v1.1 project, follow [migration-v1.1-to-v1.2.md](references/migration-v1.1-to-v1.2.md). Never backfill unverifiable evidence locations merely to satisfy the new schema.

### Mandatory pre-screening contract

Before either title/abstract pass begins:

1. Load an explicitly PI-approved Gate 1 specification and topic-specific eligibility rulebook. Screening cannot start from an unstructured conversational summary alone.
2. Validate the rulebook against `references/eligibility-rulebook.schema.json` or an approved equivalent inherited from the Gate 1 package.
3. Freeze and hash the rulebook, screening input dataset, permitted evidence fields, A1 instructions, A2 instructions, model/runtime configuration, and reference-answer access state.
4. Assign every record a stable ID and input-record hash. Both passes must receive identical record IDs and bibliographic content.
5. Declare the reference answer `sealed` or `not_available`. A benchmark or retest cannot start if prior eligibility answers are exposed to either pass.

Prepare the run with `scripts/run_stage3.py prepare`, declaring `operational_unblinded` (default) or `benchmark_blinded`. This mode affects only the later human queue; A1 and A2 remain information-isolated from each other. Execute both passes using only their pass-specific inputs, register immutable decisions and provenance, then run `audit-passes`. Read [run-manifest.schema.json](references/run-manifest.schema.json) when integrating another execution environment.

Read [screening-transparency-contract.md](references/screening-transparency-contract.md), [model-screening-contract.md](references/model-screening-contract.md), and [article-type-routing-contract.md](references/article-type-routing-contract.md) before configuring the passes. New model-derived decisions must conform to [screening-decision-v1.4.schema.json](references/screening-decision-v1.4.schema.json) and link to a valid [model-inference-event.schema.json](references/model-inference-event.schema.json). Earlier schemas are retained only for migration.

For every record, send the complete permitted title/abstract record and frozen criteria to the model. In benchmark or ablation runs, use one record per inference. Do not use keyword matching, regular expressions, or deterministic branches to make the terminal eligibility decision. Deterministic code may prepare requests, validate exact quotes and offsets, enforce schemas, and reject malformed output without changing the model's scientific judgment.

Run A1 once and A2 once, freeze both independently, and derive single-A1, single-A2, and dual A1+A2 arms from those same outputs. Do not rerun a pass separately for each arm because model sampling variation would confound the ablation.

### Pass A: title/abstract screening

- Apply only criteria resolvable from title/abstract.
- Use conservative inclusion: retain uncertainty for full text.
- Record one primary reason for exclusion.
- Perform two structurally different passes when the review is being benchmarked, audited after a missed study, or the PI requests a high-assurance screen:
  - Pass A1 uses direct eligibility evidence and conservative rule-based exclusion.
  - Pass A2 uses an exclusion-challenge approach: actively search for reasons an A1 exclusion could still contain eligible subgroup, comparator, or companion-report data.
- Reconcile disagreements only after both passes are frozen. Do not let A2 read A1's decision field.

#### Mandatory A1 execution standard

- Apply the approved rulebook dimension by dimension.
- Interpret linguistic scope: distinguish the study population from background conditions, prior indications, outcomes, adverse events, exclusion criteria, comparator descriptions, negation, and rescue treatment. An isolated keyword is never sufficient terminal evidence.
- Exclude only when stage-appropriate evidence explicitly satisfies an exclusion rule. Absence of information in an abstract is not exclusion evidence unless the approved protocol makes reporting itself the target construct.
- Use `retrieve` when eligibility is supported or incompletely reported, and `citation_context` only for a predeclared secondary-source type.
- Classify design/report-type evidence as structured, title-explicit, abstract-only, conflicting, or not applicable. An abstract-only lexical match cannot silently remove a record from retrieval. Record visible primary-trial signals and require human review when an exclusion/context proposal conflicts with them.
- Record a criterion-level assessment for every rule materially used in the decision. Each assessment contains a concise audit rationale, judgment, evidence status, every field checked, and zero or more exact evidence anchors. Reported evidence requires all relevant short passages with the true source field and exact character offsets; `not_reported` requires fields checked and no invented quote.
- Store concise audit rationales only, not hidden chain-of-thought. A single generic title anchor cannot stand in for evidence actually drawn from the abstract.

#### Mandatory A2 execution standard

- Screen the complete identical record set independently; do not run A2 only on A1 exclusions.
- Do not expose A1 decisions, rationales, confidence, or aggregate results to A2.
- Apply the same approved eligibility rulebook but use exclusion-challenge logic. Before excluding, test for potentially eligible subgroups, alternative terminology, eligible comparators, outcomes likely reported only in full text, companion reports, and ambiguity requiring retrieval. Do not rescue an explicit closed-world hard exclusion such as a clearly ineligible publication type. Contradictory article-type evidence becomes `unresolved_retrieve`, not automatic rescue.
- Explicitly challenge lexical scope and negation before exclusion. Terms such as an adverse-event name, a historical indication, `ineligible for`, `not considered for`, `refused`, or rescue treatment do not establish that the named condition or procedure defines the randomized population or intervention.
- Independently evaluate report-type evidence strength and primary-trial conflicts. Do not reuse A1's terminal keyword routing. Terms such as `per protocol` in an abstract do not establish that the article is a protocol publication.
- Record the same structured fields as A1 plus the challenge basis. Uncertainty defaults to `retrieve` or `unresolved_retrieve`.

#### Mandatory transparency audit and freeze

- Freeze and hash A1 and A2 outputs separately before viewing disagreements.
- Run `scripts/audit_screening_transparency.py` before reconciliation. It must confirm identity with the frozen corpus, matching input hashes, valid rule IDs, exact source anchors for every decision, complete run provenance, A2 information isolation, and sealed reference answers.
- Any blocking flag prevents reconciliation unless the PI signs a dated, versioned exception. Never repair a failed audit by silently rewriting individual decisions.
- Generate the internal decision audit, public audit table without copyrighted abstract excerpts, pass agreement metrics, decision counts, rule-use frequencies, and confidence distributions.

#### Reconciliation boundary and learning rule

- Reconciliation is a distinct adjudication stage, not a third adaptive screening
  pass. Before opening disagreements, freeze: the protocol criteria, both pass
  outputs, the adjudication questions, and the permitted evidence fields.
- Reconciliation normally adjudicates disagreements. A record retained by both
  passes is `retrieval_locked` and cannot become a title/abstract scientific
  exclusion. It may be routed to `citation_context` only when deterministic
  bibliographic evidence establishes that it is a review, guideline, protocol,
  registry record, or other predeclared secondary source. A proven duplicate or
  companion report may receive an administrative linkage disposition, never a
  silent scientific exclusion.
- Adjudicate each disagreement against the approved protocol using only evidence
  available at that screening stage. Permitted title/abstract-stage evidence is
  bibliographic identity, publication type, title, abstract, registry identifier,
  and predeclared companion-report clues. Do not use old benchmark decisions,
  downstream full-text results, effect direction, statistical significance, or
  the desire to reduce retrieval workload.
- A disagreement may be resolved as `retrieve`, `exclude`, or
  `unresolved_retrieve`. Use `retrieve` for routine missing information. Reserve `unresolved_retrieve` for material ambiguity with competing interpretations that could change eligibility, evidence stratum, or report linkage; record its taxonomy, competing interpretations, consequence, and resolution target. Uncertainty defaults to retrieval. Record which pass was
  overturned, the protocol criterion applied, the quoted evidence, adjudicator,
  date, and confidence.
- Reconciliation may correct a pass-specific application error, such as a false
  population synonym, review-versus-primary-study misclassification, or failure
  to recognize an extractable subgroup. It must not invent a new eligibility
  criterion or narrow an approved criterion after seeing the candidate set.
- Once a record is frozen as sought for full-text retrieval, do not move it back
  to title/abstract exclusion to save work. Resolve it at report retrieval or
  full-text eligibility, preserving its PRISMA path. Administrative corrections
  are allowed only for proven duplicate/identity-linkage errors and require an
  audit note plus regenerated counts.
- Errors discovered while reconciling form a versioned error taxonomy and may
  improve the next workflow version. Do not repeatedly rerun and tune the current
  benchmark until it matches the reference answer. Freeze the current benchmark,
  label development cases, and test revised rules on a separate validation review
  or a prospectively held-out subset.
- Preserve secondary evidence in a separate `citation_context` pathway:
  systematic reviews, guidelines, protocols, and registry records do not enter
  primary-study synthesis, but support backward/forward citation searching,
  report-to-study linkage, and omission auditing.
- Route every newly identified eligible systematic review into a versioned citation-search addendum. Search its reference list and any prespecified cited-by source, add new candidates to the master corpus, complete human-reviewed deduplication, and screen them under the unchanged frozen rulebook. Do not treat addendum records as informally rescued exceptions.
- Before freezing reconciliation, run `scripts/audit_reconciliation.py`. Review
  the transition matrix and blocking flags. Gate closure requires zero unresolved
  hard flags or a dated, versioned PI exception. At minimum, block:
  `retrieve/retrieve -> exclude`; identifier-set or duplicate-row mismatches;
  disagreement exclusions without a protocol criterion, quoted stage-appropriate
  evidence, adjudicator, date, and confidence; and inconsistency between the
  reconciled retrieval set and the downstream retrieval inventory.
- Reconciliation exclusions must cite the exact approved Gate 1 rule ID. Free-text reasoning without a valid rule ID is insufficient.
- Report separately: A1/A2 agreement, records rescued by A2, records rescued during reconciliation, exclusions overturned in either direction, unresolved retrievals, and added retrieval workload attributable to high-assurance screening. These are audit metrics, not diagnostic-accuracy claims unless a human-adjudicated reference standard exists.
- A full-text finding may exclude a retrieval-locked record at the report/full-text
  stage with exact evidence. It must not be back-propagated to rewrite the frozen
  title/abstract decision.

### Mandatory human adjudication and consensus-exclusion audit

- Every A1/A2 disagreement, every `unresolved_retrieve`, and every record carrying an article-type risk review flag must be adjudicated by at least one human reviewer. Sort the queue P1/P2/P3 according to the article-type routing contract; priority never waives review. Ordinary reviews use the generated `operational_unblinded` queue showing A1/A2 labels, decisions, rules, concise rationales, confidence, and evidence anchors after both passes are frozen. Benchmark/validation runs use `benchmark_blinded`, with an independent human judgment recorded before AI output is revealed. Never describe operational unblinded verification as an independent reference standard.
- Human ambiguity defaults to `retrieve`. If the reviewer cannot resolve a material issue, escalate to the PI or a second human reviewer rather than forcing an exclusion.
- Before the Stage 3 candidate set is frozen, a human reviewer must audit a reproducibly selected sample of records excluded by both A1 and A2. Read [human-screening-review-contract.md](references/human-screening-review-contract.md).
- Generate the sample with `scripts/sample_consensus_exclusions.py`, preserving the random seed, sampling frame, rule strata, selected IDs, date, and script version. The default detection sample is at least 59 consensus exclusions, or all when fewer than 59 exist, with at least one record from every represented primary exclusion-rule stratum when feasible. The PI may approve a different prespecified sample before viewing results.
- Generate a separate rule-and-evidence-strength-stratified sample of consensus `citation_context` records with `scripts/sample_consensus_citation_context.py`. Use the same default minimum of 59 or all records when fewer exist. A context record rerouted by the human reviewer triggers documented remediation of its implicated stratum.
- The reviewer assesses sampled consensus exclusions in the prespecified run mode. Operational reviews may use the unblinded queue for efficiency; benchmark runs remain blinded. Record all judgments using [human-screening-review.schema.json](references/human-screening-review.schema.json).
- If any sampled consensus exclusion is rescued, retain it for retrieval, classify the error, and audit all consensus exclusions in the implicated rule/error stratum. For a benchmark, do not tune and rerun the frozen AI passes; preserve the miss as an observed error and defer rule changes to a future workflow version.
- Run `scripts/audit_human_screening_review.py`. Missing disagreement/risk adjudication, incomplete exclusion or citation-context sample review, undocumented rescues, or unresolved remediation blocks the Stage 3 freeze unless the PI signs a dated exception.

Stop at **Gate 3: PI confirms the reconciled title/abstract candidate set, human adjudications, consensus-exclusion audit, and any unresolved records.**

Before Gate 3 closure, preserve a Stage 3 transparency package containing the frozen rulebook and hashes, pass manifests, immutable A1/A2 decisions, one-record model requests, raw structured model responses, inference-event ledgers, model provenance audits, transparency audit outputs, human adjudications, consensus-exclusion sampling frame and review, reconciliation audit outputs, public audit table, model/prompt/runtime metadata, human verification status, rescues and remediation, and any PI exceptions.

Register successful human-review and reconciliation audit bundles with `scripts/run_stage3.py`, then use `close` to create the immutable Stage 3 freeze manifest. Run `verify` before beginning retrieval. The optional Human-review workbench is a benchmark/validation convenience and is not required; the substantive human adjudication and verification rules above still apply.

## Stage 4 — Retrieval and full-text eligibility

1. Read [stage45-source-controls.md](references/stage45-source-controls.md). For every frozen retrieval candidate, start with PubMed and inspect full-text options; record even no links or access failure. Follow a verified PubMed/PMC full report when available; otherwise prioritize the publisher/DOI page, then institutional access, repositories and library services. Do not stop after one familiar site.
2. Handle cookie/consent overlays when they block legitimate access.
3. Do not retrospectively move a Stage 3 retrieval candidate to title/abstract exclusion. Proven identity, duplicate, erratum, protocol, or companion-report dispositions belong to report linkage; otherwise unresolved nonretrieval remains E08.
4. Give the PI only the shortlist that genuinely requires manual retrieval. Keep nonretrieved potentially eligible reports as E08 until retrieval closes.
5. Register every downloaded file with document_id, original record_id/report_id, locator/hash, expected and observed identity and content checks before using it. Supplements link to the same main report. Filename or download success alone is insufficient. Assess each retrieved report against the approved criteria; link companion reports to one study/cohort and prevent double counting.
6. Store every report-level decision using [fulltext-decision.schema.json](references/fulltext-decision.schema.json). Complete a criterion-by-criterion matrix (`met`, `not_met`, `unclear`, or `not_applicable`) covering every assessed rule. Each substantive judgment requires a concise verbatim passage and exact page/table/section/supplement location. Scientific exclusions require an approved rule ID, exclusion code, and human verification; final inclusions cannot retain an unresolved or failed applicable criterion.
7. Never use citation_context as a Stage4 primary disposition or to bypass reading a retrieved report. Make the protocol include/exclude/unresolved/linkage decision; add citation_context_tag/reason only as an independent annotation. Preserve the frozen Stage3 path. Search references directly from the full verbatim citation before normalizing metadata; use reference_lookup.py to record results and parent/source IDs in an Excel-readable CSV/workbook. New discoveries still enter the existing addendum/screening pathway. A nonretrieved report cannot receive a scientific exclusion. It remains `unresolved` with retrieval status recorded separately.
8. Run audit_stage4_coverage.py on frozen candidates, route logs, document identity manifest and decisions, then run `scripts/audit_fulltext_transparency.py --coverage-manifest coverage.json` and the PRISMA invariants. Blocking identity, linkage, evidence, verification, rule-mapping, retrieval/eligibility, or count errors prevent Gate 4 closure unless the PI signs a dated exception.

Record report-to-study relationships using [report-study-linkage.schema.json](references/report-study-linkage.schema.json) and run `scripts/audit_report_study_linkage.py`. AI may propose links, but final inclusion requires a locked, human-verified study link; unresolved cohort overlap blocks quantitative use. For every final include/exclude decision, record the source-document hash, version, OCR and supplement status, plus page/table/figure-level evidence anchors. Unverified OCR cannot be the sole basis of a final decision.

Log every access attempt as JSONL using [retrieval-attempt.schema.json](references/retrieval-attempt.schema.json), and close each report using [retrieval-closure.schema.json](references/retrieval-closure.schema.json). Run `scripts/audit_retrieval.py` before assigning E08 or closing retrieval. Technical failures remain retryable unless a documented later attempt resolves them; a scientific exclusion must never appear in the retrieval log or closure record.

Stop at **Gate 4: PI confirms the unresolved retrieval list and final full-text eligibility set.**

Before Gate 4 closes, build a report-level crosswalk for every included study cited by each eligible seed review using [prior-review-crosswalk.schema.json](references/prior-review-crosswalk.schema.json). Run `scripts/audit_citation_search.py` against the approved plan, run log, crosswalk, master corpus, and current PRISMA state. Every prior-review citation must be matched, screened, scientifically excluded with a rule, linked as a duplicate/companion, or covered by a dated PI exception. An unexplained missing or unresolved study blocks Gate 4.

## Stage 5 — Extraction, appraisal, analysis and certainty

For v1.8.0, read [stage56-workflow-contract.md](references/stage56-workflow-contract.md) when entering Stage 5 or resuming Stage 5–6. Use `scripts/stage56_workflow.py` in a dedicated downstream sidecar. It integrates the existing extraction/provenance auditors, R/metafor runner and reporting exporter; it preserves Stage 1–3; v1.8.0 intentionally updates Stage4 source controls. Read [extraction-self-verification.md](references/extraction-self-verification.md), [pairwise-analysis-contract.md](references/pairwise-analysis-contract.md) for a requested MA, and [reporting-and-analysis-contract.md](references/reporting-and-analysis-contract.md) for checklist selection/export.

Follow this order, while permitting earlier evidence collection:

1. **Source-linked extraction.** A mandatory per-report source_package ledger must document main-text and publisher supplement searches, every found file, report identity linkage and relevant content review; not_found needs actual search evidence, and blocked/unread material remains a gap unless a scoped PI exception is recorded. Read [stage45-source-controls.md](references/stage45-source-controls.md). Validate with audit_source_package.py and register the source_package before analysis or final GRADE/SoF. Publication actual results remain primary; registry values are supplemental.  Retain report/study/arm identities, analysis populations, outcome definitions, time windows, event units, original measures, adjustments, missingness, source hashes and exact page/table/figure/section anchors. Read narrative plus Table1/outcome tables and footnotes; publication/correction/supplement takes priority over registry plans. Never add an overall total to an included arm or overlapping subgroup; never infer subgroup effects from subgroup prevalence, rounded percentages or composite component sums.
2. **Outcome-specific appraisal.** Prepare RoB2 or the appropriate design-specific tool with version, variant, signalling answers, checked evidence, domain rationales and overall proposal. Review sources with the LLM/reviewer; deterministic scripts cannot classify clinical bias. Keep subjective harms separate from blindly adjudicated clinical outcomes. Incomplete evidence is explicit, not automatically low risk or automatic exclusion.
3. **Analysis plan.** Define exact evidence roles, populations, contrasts, outcomes, estimands, original/calculated measures, time windows, missing/sparse-data rules, model/inference, sensitivities and reasons not to pool. Advanced requests are recorded for researcher handoff; this release remains SR-first with bounded basic pairwise MA.
4. **Analysis dataset.** Select an explicit subset with per-number mappings to genuine publication evidence, arm coverage, cohort/population and units. Preserve unready master rows. Require current source and extraction audits; an empty/partial-ready set cannot become formally frozen.
5. **Computation or documented nonanalysis.** With explicit calculation authorization, use the integrated runner for raw-arm OR/RR/RD/MD/SMD, FE/DL/REML and normal-z95%CI within its stated restrictions, including actual PDF/SVG forest output, versions, models, logs and hashes. Do not pool clinically incompatible data, dependence or unsupported zero/occurrence counts. If no compatible analysis is possible or requested, record the reason and any requested external method; SR reporting continues without manufacturing estimates.
6. **Concurrent advanced-method question and handoff.** At the computation/nonanalysis step explicitly ask the PI whether NMA or another MA method is wanted. Record `additional_methods` as `no`, `handoff` plus named methods, or `deferred` plus reason using the controller typed decision. Do not infer a decline from silence; basic MA may proceed while awaiting an answer. Resolve or explicitly defer before final GRADE/SoF. If requested, generate the separate JSON/Markdown/HTML analysis handoff plan with research scope/estimands, available source manifests, extra data collection requirements, models/assumptions, candidate tools and version validation, diagnostics, sensitivities, outputs, open decisions and responsibilities. Read [advanced-analysis-handoff.md](references/advanced-analysis-handoff.md). Require a source-linked feasibility memorandum as the first scientist deliverable, before final advanced specification or execution: proceed, conditional, do not proceed, or insufficient information. Assess data sufficiency and method assumptions; for NMA assess actual nodes/connectivity/transitivity, and do not manufacture dose nodes to turn a two-node comparison into rankings. Generate the memorandum draft with the handoff and obtain documented scientist/PI review before any advanced execution. This is a draft for the medical data scientist; do not execute advanced methods, claim all data available, or send it externally.
7. **GRADE finalization.** GRADE preparation may begin earlier; finalize the evidence-body assessment after available analysis or justified nonanalysis. Use five explicit domain judgments and explain certainty, imprecision thresholds and whether choices were prespecified or post hoc. GRADE does not require MA. Keep unassessable evidence as such rather than assigning a low/very-low rating by default.
8. **Summary of findings.** Link effects to the actual run or original reported measure, retain population/time/definition and study counts, and show certainty and rationale. Absolute effects require a stated reference risk and a compatible measure; do not treat HR/OR as RR.

Default to one consolidated batch review table, not a compulsory question-by-question conversation. Offer guided discussion when requested. Preserve unchanged prior decisions and collect corrections in a versioned ledger.

Have a designated human reviewer verify all included reports and quantitative cells before final inference. Distinguish batch acceptance, actual source value/quote confirmation, permission to calculate, and formal freeze. Never invent human confirmation or reinterpret proposal acceptance as personal source checking. Use explicit `review` or `simulation` mode when authorized to demonstrate a workflow without formal verification; label resulting tables/plots/status honestly rather than using numerical-validation fixtures as a bypass.

Stop at **Gate 5: PI approves the scoped evidence package and preflight supports its declared mode**. The controller records the separate gate decision and writes a versioned snapshot. A simulated gate is not an analysis-ready clinical freeze. Preserve upstream eligibility/linkage gaps in an explicit handoff or scoped exception, without rewriting historical screening or inventing PRISMA totals.

## Stage 6 — Reporting, checklist and local manuscript handoff

Finalize reporting after Stage5's data, appraisal, analyses/nonanalysis, GRADE and SoF outputs. Reporting evidence can accumulate earlier; final item locations must point to the actual manuscript version, not just a data file.

- Use the appropriate reporting profile (main PRISMA guideline and applicable supplements). Keep operational labels distinct from official wording. Source-check imported extension catalogs; a missing Harms/DTA/IPD index remains a gap, not an automatic replacement with2020.
- Export checklist item status, evidence hashes, manuscript section/table/figure/page locations, reasons for N/A and unresolved reporting items through `reporting_toolkit.py` via the controller. Partial/missing/pending items remain visible; a draft integrity pass is not final compliance.
- Use the unchanged validated PRISMA builder on a reconciled count state. Match final report/study totals to the verified full-text handoff. Unknown full-text or inclusion counts block a validated final flow; do not use selected PI-supplied reports or subtraction to manufacture them. A clearly labelled process sketch is permissible for simulation, never a verified PRISMA diagram.
- Assemble study characteristics, individual effects, appraisal, forest plots, SoF, exclusions, exact search appendices, protocol changes, source/analysis limitations, code/data availability, target-journal needs and AI disclosure. Do not invent registration, funding, interests or a public repository.
- Produce a local handoff using [handoff-schema.md](references/handoff-schema.md): exact methods/results, evidence roles, defensible/prohibited claims, missing inputs, approved exceptions, paths and hashes. Advanced analyses remain a textual/data handoff to the researcher or future statistics skill.

Stop at **Gate 6: PI accepts the reporting package in its declared mode**. Do not message another task without authorization. If an external writing task is explicitly requested, require its actual receipt before claiming transfer complete; a local PI handoff must not invent an external receipt. Simulation or incomplete exports never become submission-ready merely because the gate was demonstrated.

## Pause, resume, and change control

- On pause, update `review_state.json` with the last completed action, next action, unresolved records, running jobs, and artifact paths.
- On resume, validate files and counts before continuing.
- Record every eligibility, protocol, or analysis change in `protocol/amendments.md` with date, rationale, prospective/post hoc status, and downstream artifacts requiring regeneration.
- Regenerate PRISMA, extraction summaries, analysis outputs, and handoff when upstream decisions change.

## Required completion statement

At each stage report:

- completed work;
- exact artifacts created;
- verified counts;
- unresolved items;
- decisions needed from the PI;
- next gate.

Never say “complete,” “all studies found,” “submission-ready,” or “handoff received” unless the corresponding validation and gate are actually satisfied.
