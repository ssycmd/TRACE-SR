# Reconciliation audit

Run this audit after both title/abstract passes and reconciliation are immutable,
but before the retrieval candidate set is frozen.

## Required inputs

- Pass A1 file with one stable identifier and one decision per record.
- Pass A2 file with the same identifier set and one decision per record.
- Reconciliation file with the same identifier set and final decision.
- For disagreement exclusions: protocol criterion, quoted stage-appropriate
  evidence, adjudicator, date, and confidence.
- Optional downstream retrieval inventory for set-equality validation.

## Permitted transitions

- `RETRIEVE + RETRIEVE` -> `RETRIEVE`.
- `RETRIEVE + RETRIEVE` -> `CONTEXT` only for deterministic predeclared
  secondary-source routing.
- Disagreements -> `RETRIEVE`, `UNRESOLVED_RETRIEVE`, `CONTEXT`, or documented
  `EXCLUDE` after adjudication.
- `EXCLUDE + EXCLUDE` -> `EXCLUDE`, or `CONTEXT` when the record is useful for
  citation searching.

Full-text evidence may later establish scientific ineligibility, but that decision
belongs to the report/full-text stage and cannot rewrite the title/abstract path.

## Freeze rule

The audit writes a transition table and a flag table. Freeze is allowed only when
there are no unresolved blocking flags, or the PI signs a dated, versioned
exception that is included in the freeze package.
