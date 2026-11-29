# Article-type routing contract

Use this contract whenever a title/abstract decision could become `exclude` or
`citation_context` because of study design or report type. Its purpose is to
retain useful automatic routing without allowing an isolated word in an
abstract to remove a primary trial from the retrieval set.

## Evidence strength

- `structured`: a normalized publication-type field or registry record
  explicitly identifies the report type.
- `title_explicit`: the title explicitly identifies the report as a protocol,
  systematic review, meta-analysis, guideline, conference abstract, case
  report, editorial, correction, or another rulebook-defined type.
- `abstract_only`: the proposed type is supported only by wording in the
  abstract. Terms such as *per protocol*, *protocol-defined*, *according to the
  protocol*, *reviewed*, or a discussion of another trial are not sufficient
  by themselves to establish report type.
- `conflicting`: structured, title, abstract, or registry evidence supports
  competing report-type interpretations.
- `not_applicable`: the decision does not depend materially on report or design
  type.

Only `structured` and `title_explicit` evidence may produce an automatic
`exclude` or `citation_context` proposal without mandatory record-level human
review. `abstract_only` and `conflicting` evidence require human review and
remain in the retrieval candidate set until that review is complete.

## Primary-trial conflict safeguard

Record every visible primary-trial signal used in screening. Signals include an
eligible intervention, eligible population, randomized or parallel design,
comparative arms, completed enrollment, numerical results, efficacy outcomes,
and adverse-event results. If an `exclude` or `citation_context` proposal
coexists with any material primary-trial signal, set
`human_review_required=true` and add `primary_trial_signal_conflict` to the
review reasons.

A citation to, summary of, or meta-analysis of RCTs may legitimately contain
trial terminology. Human review determines the final route; the conflict flag
does not automatically convert the record to a primary study.

## Pass separation

A1 applies direct rule-by-rule classification. A2 independently challenges
report-type and design exclusions using primary-results evidence and must not
reuse A1 decisions or a shared terminal keyword shortcut. Shared controlled
vocabularies are allowed, but each pass must independently evaluate evidence
strength and conflicts.

## Human review and sampling

Human review is mandatory for disagreements, unresolved decisions, every row
with `human_review_required=true`, and the reproducible consensus-exclusion
sample. Also sample consensus `citation_context` records stratified by primary
rule and evidence strength. A rescue from either sample triggers remediation of
the implicated rule/error stratum. Human uncertainty defaults to retrieval.

## Review priority

Assign and sort mandatory review records as follows:

- `P1`: article-type conflict, primary-trial-signal conflict, or a material unresolved decision.
- `P2`: pass disagreement or abstract-only article-type evidence without a P1 signal.
- `P3`: prespecified quality-control samples of otherwise low-risk consensus exclusions or citation-context routes.

Priority changes review order, not the evidence standard or the requirement to finish every mandatory review before Gate 3 closes.
