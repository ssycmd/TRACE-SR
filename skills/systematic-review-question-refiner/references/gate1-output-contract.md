# Gate 1 output contract

Produce a human-readable specification, two machine-readable Gate 1 artifacts, and a Stage 2 transition pair. All must carry the same version, date, topic identifier, and approval status.

## Human-readable specification

1. Status, version, date, and approval statement
2. Review rationale and intended decision
3. Protocol-ready primary question
4. Framework and structured elements
5. Operational inclusion and exclusion criteria
6. Primary estimand
7. Outcomes, definitions, and time windows
8. Designs and report forms
9. Analysis units, denominators, and report linkage
10. Evidence strata and non-pooling rules
11. Subgroup hypotheses
12. Date, language, geography, setting, and source boundaries
13. Borderline decision rules
14. Human adjudication and verification
15. Unresolved items and assumptions
16. Preliminary search concept blocks with provenance to questionnaire/protocol fields, labeled non-definitive and not database-ready
17. Preliminary synthesis plan

## Machine-readable outputs

- Validate the Gate 1 file against `gate1-specification.schema.json`.
- Validate the handoff rulebook against `eligibility-rulebook.schema.json`.
- State explicitly that Gate 1 freezes semantic scope, not exact database syntax. The downstream search stage must translate, human-review, hash, and freeze each database/platform query separately.
- Preserve PI responses separately from AI interpretations.
- Allow `unresolved` only when its downstream consequence is recorded.

## Mandatory Stage 1 to Stage 2 transition

After Gate 1 approval, create both `gate1-to-stage2-brief.md` and `stage2-handoff.json`. The brief restates the approved question, framework, PICO/PECO or other structured elements, inclusion criteria, exclusion criteria, estimand, outcomes, time windows, eligible designs and report forms, evidence strata, non-pooling rules, unresolved items, and search implications. The JSON must conform to `stage2-handoff.schema.json` and retain hashes of the approved Gate 1 specification and rulebook.

Show the brief to the PI before Stage 2 query construction. It is a semantic handoff, not a database query and not permission to infer omitted criteria.

## Rulebook requirements

Rules must have stable IDs, identify the domain, state the action, restrict permitted evidence fields, define ambiguity handling, preserve separate review and quantitative eligibility, and cover mixed populations, companion reports, and secondary evidence where applicable. Eligible design and report-type lists require a closed-world hard-exclusion rule with an explicit whitelist and A2 rescue disabled for unambiguous out-of-set evidence.

## Approval state

Allowed states are `provisional`, `approved`, and `superseded`. Only an explicit PI statement changes `provisional` to `approved`; record it verbatim.

## Cross-artifact invariants

- Topic ID, version, date, review type, primary question, and status agree.
- Every exclusion rule maps to an approved criterion.
- Every primary outcome has a definition and time window.
- Every co-primary estimand is labeled.
- Every design maps to an evidence stratum.
- Non-pooling rules do not contradict synthesis plans.
- Unresolved items list downstream effects.
