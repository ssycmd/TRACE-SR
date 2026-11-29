# Stage 5 extraction self-verification

Use this contract for participants, sites, baseline characteristics and numerical outcome extraction. It governs Stage 5 only. Preserve upstream sources and decisions; all new checks live in extraction sidecars.

## Authoritative sources

Use the final primary publication, read with its corrections and relevant supplements, as the default source for actual enrolled/randomized/analyzed participants, actual participating sites and study results. Record document version and any correction that supersedes an earlier value. A registry is a supplementary source: planned recruitment, planned centers, actual enrollment and analyzed populations are different quantities. Never silently fill a final publication value from ClinicalTrials.gov or another registry. If the publication lacks the value, record `not_reported`, preserve the registry value as supplemental/provisional and label its planned/actual/unclear status. Using it as a final analysis value requires a dated PI exception with reasons and its own registry anchor. Protocol/registry information can still inform planned methods without becoming observed final results.

## Two-location reading

For participant numbers, sites and baseline information, read both relevant narrative sections (Methods, Results, participant flow and supplements as needed) and Table 1 including headings/footnotes. Record `text_check` and `table_check` with the exact quantity/population, value, source role, path/hash, quote and location. Table 1 may legitimately contain an analyzed subset while the text gives total randomized; label these as separate quantities rather than forcing equality. For numerical outcomes, read the relevant outcome table/figure and corresponding narrative, rather than expecting every outcome in Table 1. Count missingness and ascertainment differences explicitly.

Each check is `reported`, `not_reported` or `conflicting`. If Table 1 does not report sites, document the scope checked and use the actual narrative source; do not invent a second confirming number. Absence is not agreement. When two reported values disagree, retain both and require a named human resolution, selected value, date and rationale. The agent should perform the two readings separately before comparing results. This is a source-checking procedure, not an independently validated second human extraction.

## Participant arithmetic

Separate `screened`, `enrolled`, `randomized`, `treated`, `ITT`, `modified_ITT`, `per_protocol`, `safety` and `analyzed` populations; retain cohort and time-window labels. Sites are centers, never participants. A report's `overall`/`total` usually includes placebo and active arms: verify its definition and footnotes; do not infer disjointness from column order.

Every participant number has `set_role` (`overall`, `arm`, `subgroup`) and explicit atomic `coverage` labels. If overall covers `[active, placebo]` and placebo covers `[placebo]`, `overall + placebo` overlaps and must be blocked. Derived totals may sum only confirmed disjoint arm sets from the same population, cohort, time window and units. Sum arm sample sizes only once; do not sum several reports from one study, overlapping subgroups, or repeated follow-up denominators. Preserve the reported overall even when using a separate derived total for reconciliation.

## Executable verification and sign-off

Save one `extraction-provenance.jsonl` row per extracted number using `extraction-provenance.schema.json`. Run:

```
python3 scripts/audit_extraction_provenance.py --input extraction-provenance.jsonl --source-root PROJECT --output provenance-audit.json --require-freeze
python3 scripts/audit_extraction.py --extraction analysis-subset.jsonl --out-dir extraction-audit --require-freeze
```

Paths are relative to source-root. The provenance auditor checks overlap, disjoint sums, population consistency, publication source priority, two-location evidence, conflicts and source hashes. It does not independently read PDFs, prove a site's meaning, or establish that every required variable was extracted. Human quote/value verification remains necessary. Its manifest binds the input file and source hashes. Never populate human-confirmation fields on a human's behalf; synthetic automated tests use clearly named test fixtures.

`audit_extraction.py` default mode can pass structural checks on a draft, but freeze permission requires a nonempty explicit subset with all rows ready and no errors. `--require-freeze` returns nonzero otherwise. Keep unready data in the master table and create an auditable approved subset rather than changing flags or silently dropping rows to pass.

The pairwise production runner additionally requires a current provenance audit and a `source_fields` map for every numerical input. It compares actual values, quantity, arm coverage, study/cohort and analysis population. An overall number cannot be mapped as an arm denominator. This protects analysis input copying as well as initial extraction. These deterministic checks complement, rather than replace, source comprehension and PI review.

## v1.7.0 controller and single authoritative table

Use the controller to keep batch acceptance, source confirmation, calculation permission and freeze separate. Confirm only the explicit analysis subset. A denominator reported solely in an outcome-table header may be recorded in `authoritative_check` after both narrative and Table1 were actually read and their absence for that exact safety population documented. This is not independent corroboration and cannot resolve conflicting values by itself. Preserve the cohort distinction rather than replacing a safety denominator with the randomized Table1 value.
