# Stage5-6 controller contract — v1.7.0

Use `scripts/stage56_workflow.py --root NEW_SIDECAR ...`. Keep the directory separate from frozen Stage1-4 files. Python standard library is sufficient for state, source checks, tables and export; actual pairwise estimation needs explicitly installed R/metafor. No auto-install or background job is created.

## Ordered work and batch review

1. Extract source-linked data, retaining the full master and unresolved cells.
2. Prepare outcome-/population-/time-specific RoB2 or appropriate appraisal. An LLM/reviewer reads the actual source; the controller validates structured evidence, not clinical interpretation. RoB2 parallel-assignment profiles contain22 operational signalling IDs, answers, concise rationales, five domains, source anchors and an overall proposal. Other variants must be declared explicitly. This is not a validated implementation of the official RoB2 decision algorithm.
3. Approve the analysis plan: question/estimand, original and calculated measures, exact contrast, populations, time window, clinical compatibility, model/inference, zero-data and dependence handling, sensitivity intentions and reasons not to pool.
4. Build a selected analysis dataset with per-number provenance. Unready master rows remain in the SR. Only the mapped source subset needs quantitative confirmation; no overall-plus-arm addition is permitted.
5. Run bounded pairwise estimation, or record why analysis was not performed. Advanced requests become a researcher handoff, not an automatic method expansion.
6. Finalize outcome-specific GRADE after inspecting available estimates, inconsistency and precision; preparation can start earlier. GRADE does not require MA. Preserve `not_assessable` with a reason instead of inventing a certainty rating. The program checks declared downgrades and identity; the LLM/reviewer supplies scientific judgments.
7. Export Summary of findings (JSON, HTML and safe UTF-8 CSV) from traceable computed, reported or narrative evidence. Reported HR stays HR; bounded absolute-risk conversion is RR only and requires a stated reference risk/source.
8. After Gate5, finalize Stage6 checklist locations, PRISMA counts, tables, figures, limitations, data/code and AI disclosure, plus a local writing handoff. Checklist evidence may be collected earlier; final export remains downstream.

Default: one consolidated review table with values, source locations, proposed judgments, missingness and decision fields. Do not require one question per turn. Guided discussion is optional on request. Preserve prior approval; do not repeatedly ask the PI to reaccept unchanged proposals.

## Independent approval dimensions

`decide --decision FILE.json` imports an explicit human/user decision. It records an assertion and provenance, not authenticated identity or independent clinical correctness. Never generate a human attestation without the actual corresponding user confirmation.

- `batch_acceptance`: `artifact_ids`, reviewer, ISO `at`, statement. Accepts proposals bound to artifact hashes. It cannot imply source checks or calculation permission.
- `source_confirmation`: explicit `attests_values:true`, `attests_quotes:true`, and exact numeric `cell_ids`, plus reviewer/date/statement. Only those cells receive verification in generated working copies. Untouched master files and unconfirmed cells are not relabeled.
- `calculation_authorization`: exact `analysis_plan_id` and `calculation_permission:true`, reviewer/date/statement. Allows a requested computation in its declared mode; it is neither source verification nor formal freeze.
- `gate5`: distinct approval of the completed Stage5 package (or explicit simulation transition). `freeze` writes its versioned snapshot after preflight. No previous batch acceptance silently closes this gate.
- `gate6`: accepts the local delivery. Formal mode requires reporting completeness and validated PRISMA totals matching a verified full-text handoff. Never claim an external writing task received the handoff without actual authorization and receipt.

One actual PI reply may explicitly authorize several scopes. Record the corresponding separate typed events without asking the same permission again; do not require the PI to write CLI JSON. Proposal acceptance still does not imply unmentioned source checking. See [interchange schema](stage56-contract.schema.json).

All decisions are appended to `events.jsonl`. `stage56-state.json` is a projection rebuilt after each action: batch acceptance, verified source IDs, calculation permission, analysis readiness, gate status and next action are separate fields. New source/plan revisions invalidate downstream active results; stale inputs, publications or outputs prevent freeze. Earlier runs/events remain in their directories.

## Modes and honest limitations

- `production`: actual dated source confirmations, current provenance and extraction checks, accepted appraisal/plan/GRADE, explicit calculation permission, protected upstream snapshot, and verified full-text handoff or a named scoped exception are needed for Gate5. A scoped handoff exception cannot manufacture comprehensive PRISMA readiness.
- `review`: actual estimates and forest plots may be computed for review from structurally valid, hash-bound per-number sources with explicit calculation permission. Values need not be marked human-verified. Results and figures are labeled review-only; no formal analysis-ready freeze is conferred.
- `simulation`: an explicit simulated Gate5 decision permits Stage6 workflow demonstration without completing human numerical verification. Actual calculations still require source structure, mappings and calculation permission. Unknown PRISMA counts remain unknown; incomplete checklist exports remain drafts. Simulation does not rewrite production flags.

`synthetic_validation` and `published_benchmark` remain numerical-validation modes in the pairwise runner; do not use them to bypass production for real clinical data. Review/simulation are explicit distinct modes, not disguised fixtures.

## Artifact registration

`register --id ID --kind KIND --path PATH [--source-root ORIGINAL_PROJECT]` registers an immutable revision. IDs are safe labels, not paths. Paths can point to read-only external source files. For relative PDF anchors, give the actual `--source-root`; default is the input file's directory.

Kinds: `extraction` (master JSONL/JSON), `provenance` (existing numeric-provenance JSONL), `appraisal`, `analysis_plan`, `analysis_input` (raw-arm JSONL), `grade`, `reporting` (a reporting_toolkit sidecar directory), `handoff`, `effects`, `prisma`, `manuscript`.

- Appraisal profile keys: `profile_id,study_id,outcome_id,population,time_window,tool,tool_version,tool_variant,signalling_questions,domains,overall`. Domains have judgment/rationale/source anchors with path/hash/location. Use `tool_variant=parallel_assignment` only for that RoB2 target; questions are1.1–1.3,2.1–2.7,3.1–3.4,4.1–4.5,5.1–5.3. Answers: Y/PY/N/PN/NI/NA. NI records insufficient evidence, not proof that the report never states it.
- Analysis plan: existing `pairwise-plan.schema.json`, plus explicit `time_origin`, optional `outcome_definition`, `estimand` and `clinical_population`. `analysis_kind=single_study` explicitly computes one study effect and CI (not MA); heterogeneity is labelled not estimable and no pooled diamond is drawn. Default `pairwise` still requires at least two independent studies. Multiple outcome/model plans use distinct analysis IDs; a revision of the same analysis ID invalidates only that scope, retaining other outcomes. Raw rows also name the real `report_id`; retain original per-trial follow-up in provenance (and optional `source_time_window`) while specifying the PI-approved common synthesis window separately.
- Provenance: existing schema and two-location checks. A safety denominator may be absent from narrative and Table1 yet directly reported in an outcome-table header. Record both absences honestly and add `authoritative_check` with source/quantity/population/value. Do not invent a second corroborating narrative number. An authoritative source does not resolve conflicting reported values without an explicit resolution.
- Handoff: `status=verified_final` or `PI_scoped_exception`, `reviewer,at,report_ids,study_ids,report_study_links,scope`; exception also needs `reason`. Scope explicitly preserves upstream retrieval/eligibility/PRISMA gaps. Every analyzed report/study pair must agree with the handoff mapping; duplicate IDs or unmatched analyzed cohorts block formal freeze. Full comprehensive reporting requires `verified_final` and matching report/study totals.
- GRADE: `profiles` with exact profile/outcome/population/time/analysis-population IDs, `status=assessed|not_assessable`. Assessed RCT profiles use `starting_certainty=high_RCT`, five named domains each with0/1/2 downgrade and reason, `certainty=high|moderate|low|very low`, plus `imprecision_basis` timing (`prespecified|post_hoc|not_defined`) and rationale. `effect_source` is `run` with a controller run ID; `reported` with a registered effects artifact/effect ID; or `narrative` with artifact/location/reason. `not_assessable` requires a reason and no invented certainty.
- Reported effect records preserve `original_measure` equal to `measure`, estimate/CI, studies/participants, source path/hash/quote/location, exact outcome/time/population, and source cell IDs. Production also requires estimate/lower/upper source-field mappings and actual confirmation. No OR/HR-to-RR reinterpretation.

## Typical command flow

```
python3 scripts/stage56_workflow.py --root /project/stage56 init --mode production --upstream-manifest /project/protected-hashes.json
python3 scripts/stage56_workflow.py --root /project/stage56 register --id extraction-r1 --kind extraction --path /project/extraction/master.jsonl
# Register provenance, appraisal, plan and input in the same way; then import the actual typed PI decisions.
python3 scripts/stage56_workflow.py --root /project/stage56 decide --decision /project/PI-batch-decision.json
python3 scripts/stage56_workflow.py --root /project/stage56 decide --decision /project/actual-source-confirmation.json
python3 scripts/stage56_workflow.py --root /project/stage56 decide --decision /project/PI-calculation-permission.json
python3 scripts/stage56_workflow.py --root /project/stage56 run
# Or: no-analysis --reason "No clinically compatible comparison" --requested-method "researcher-selected external method"
# Register/accept the completed GRADE artifact after results (or the documented no-analysis path).
python3 scripts/stage56_workflow.py --root /project/stage56 sof
python3 scripts/stage56_workflow.py --root /project/stage56 audit
python3 scripts/stage56_workflow.py --root /project/stage56 decide --decision /project/PI-gate5-decision.json
python3 scripts/stage56_workflow.py --root /project/stage56 freeze
# Register a reporting_toolkit profile/checklist, manuscript and validated PRISMA state.
python3 scripts/stage56_workflow.py --root /project/stage56 export
```

The existing numeric/source checks and R/metafor runner are called by the controller, not replaced with CASE-specific arithmetic. Unsupported zero/occurrence/lesion/shared-control or mixed-design inputs fail; use `no-analysis` with a reason and an explicit handoff rather than silently reducing workload.

## Migration and validation

Keep v1.6.1 files and historical case outputs intact. Register normalized copies of existing artifacts with parent hashes; do not import an independent review calculation as a verified production run. Rerun through the controller in the appropriate mode. Old `review_state.json` is historical; point new work explicitly to the controller's authoritative state file instead of silently overwriting upstream state.

Tests cover actual production/review/simulation computation, batch-vs-source separation, no-MA SR, GRADE/SoF, missing Harms catalog, valid/invalid gates, source/hash mutation, input identity, count/measure protection and local Stage6 delivery. Synthetic test attestations are not real human scientific verification. Numerical validation does not establish extraction accuracy or validate clinical judgments.

## v1.7.1 concurrent additional-method decision

Between analysis/nonanalysis and final GRADE, the ordered controller includes `additional_methods`. Ask during computation, continue authorized basic computation, then record no / requested handoff / explicit deferral before GRADE/SoF finalization. See [advanced-analysis-handoff.md](advanced-analysis-handoff.md) for typed decisions, outputs and boundaries. Scientific input revisions invalidate the choice; source confirmation and calculation permission remain independent. Generated plans have hashed JSON/Markdown/HTML files, retained uncertainties and are included in Stage6. No advanced analysis is performed.
