# Additional-method question and statistical handoff (v1.7.1)

At Stage5 computation or documented nonanalysis, ask: 「除了目前的基礎 pairwise MA，是否需要 NMA 或其他 MA 方法？若需要，請指定方法；我會產生交接分析計畫給醫學資料科學家。」

This is a concurrent question, not a prerequisite to running the existing authorized basic analysis. It can be part of the consolidated batch review. Before current GRADE/SoF finalization, record an explicit no, requested handoff, or reasoned deferral. Do not silently decline on behalf of the PI. A deferral permits current bounded reporting, while retaining a visible pending external decision.

Use the existing controller `decide --decision FILE` with:

```json
{"kind":"additional_methods","choice":"handoff","methods":["Frequentist random-effects NMA with OR and P-score"],"reviewer":"ACTUAL_REVIEWER","at":"ACTUAL_ISO_DATE","statement":"Actual PI request and scope"}
```

For no additional methods, set `choice` to `no` and omit methods. For deferral, use `deferred` and include `defer_reason`. Record actual answers, not template identities. The controller binds choices to current analysis plans and extraction/provenance/appraisal/input revisions. Revised scientific inputs invalidate the active choice and generated handoff; ask only about the changed scope. Historical decisions/files remain in the ledger. Repeating a choice creates a new immutable revision.

## Output and interpretation

The integrated generator creates `advanced-handoff/DECISION_ID/analysis-handoff-plan.json`, `.md`, and `.html`. Files are hash checked and copied into Stage6 delivery. Contents include:

- Research questions, PICO/estimands and exact linked baseline analysis plans; missing details remain TBD.
- Available artifact paths/hashes, existing basic analysis runs and documented nonanalysis at generation time.
- Field-specific collection/reconciliation checklist, study/report linkage, arm data, original effect measure, time windows, dependence, design strata, clinical modifiers, and exact source verification needs.
- NMA node definitions, connectivity, transitivity, multi-arm structure, inconsistency and ranking interpretation; IPD requests instead add access/governance, participant dictionary, harmonization and one-/two-stage choices. Custom methods retain an explicit scientist specification task.
- Models/assumptions and open choices; candidate tools, version/capability validation, diagnostics, sensitivities, required outputs, reproducibility and responsible parties.

This is a **draft handoff plan**, not a claim of a complete statistical specification, accessible IPD, installed advanced engines or advanced results. Collection requirements are not automatically classified as absent; the scientist reconciles available/verified/unavailable/not applicable. Software candidates are not claims of current versions or tested advanced capability. No new advanced libraries are installed and no advanced model is fitted. No external message is sent.

Generate or reissue the handoff after basic analysis if its newly completed results must be in the snapshot. Stage6 also includes the actual current basic outputs separately. The original basic analysis plan remains distinct from this additional handoff plan.

Current GRADE/SoF concern completed pairwise or narrative evidence. Future NMA/IPD results need their own appropriate certainty review and revised SoF; a pending advanced plan neither blocks the bounded current review nor becomes a completed analysis/checklist claim. A requested NMA does not itself make PRISMA-NMA applicable to already completed pairwise reporting.

## Mandatory first deliverable: feasibility memorandum

The generator also exports `feasibility-memorandum.json` and `.md`. They are draft assessment requirements, initially `not_assessed`; the plugin does not invent a scientist/PI verdict. Carry any feasibility notes already in the linked analysis plan as notes, not newly verified conclusions.

Before final advanced statistical specification or execution, the scientist and PI must document one of: proceed, conditional, do not proceed, insufficient information. The memorandum must state the research question, available source-verified inputs and missing data, required assumptions and diagnostics, evidence anchors, unresolved issues, remediation, alternatives and responsible reviewers/date.

For NMA, inspect actual treatments and outcome/time/population-specific connectivity, clinical transitivity and whether inconsistency checks are identifiable. A two-node direct comparison does not add multi-treatment indirect ranking information. Do not split doses just to manufacture nodes; any regimen nodes require clinical justification and credible comparability. Pairwise MA or narrative synthesis can be the appropriate recommendation. For IPD, assess actual access, governance and harmonization before assuming feasibility.

The feasibility memo is the first requested scientist output. It is included in the hash-protected handoff directory and Stage6 export, without implying advanced execution authorization. Batch approval or requesting NMA does not count as approving a completed feasibility assessment.
