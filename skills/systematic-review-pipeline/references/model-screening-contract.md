# Model screening contract

Use this contract whenever Stage 3 decisions are described as AI-, model-, or
LLM-assisted. Deterministic scripts may prepare inputs, validate outputs,
calculate evidence offsets, manage checkpoints, and run audits. They must not
substitute lexical matches or hand-written branches for the model's scientific
eligibility judgment.

## Execution unit

- The default benchmark unit is one complete record per model inference.
- Supply the full permitted `title`, `abstract`, `publication_type`,
  `identifier`, and `registry_link` values without truncation.
- Supply the frozen pass prompt and approved rulebook. Do not expose the other
  pass or a reference answer.
- Small batches are permitted for an operational review only when each record
  receives a separate structured response and the batch size is frozen before
  execution. Benchmark and ablation runs use one record per inference.

## Model responsibility

The model applies the rulebook dimension by dimension and resolves linguistic
scope. It must distinguish population from background, outcomes, adverse
events, exclusions, comparators, prior indications, negation, and rescue care.
An isolated keyword is not terminal evidence. When two plausible contextual
interpretations change eligibility, use `unresolved_retrieve` and human review.

A1 applies direct eligibility assessment and conservative exclusion. A2
independently applies exclusion-challenge reasoning to the identical corpus.
A2 never reads A1 output. Run A1 once and A2 once, freeze them separately, and
derive single-A1, single-A2, and dual-pass ablation arms from those same frozen
outputs so repeated model sampling does not confound the comparison.

## Required provenance

For every record retain a model inference event and the raw structured model
response. Each event records the provider, model name and version, inference
event ID, request and response hashes, parameters, timestamps, pass ID, record
ID, prompt and rulebook hashes, and provider response ID when available. A
locally generated event ID is acceptable when the provider exposes none, but
the raw response and its hash remain mandatory.

Every decision links to exactly one event with:

- `judgment_backend: llm`
- `decision_origin: model_output`
- `inference_event_id`
- `model_request_sha256`
- `model_response_sha256`

Never label a deterministic classifier as `hybrid`, `AI-assisted`, or a model
run. Missing inference events, missing raw responses, fabricated provider
metadata, one event covering multiple benchmark records, or response-hash
mismatches block pass registration and Gate 3.

## Deterministic post-processing

The model returns short verbatim evidence quotes and their source fields.
Deterministic code may locate an exact quote and add character offsets. If a
quote is absent, duplicated ambiguously, or assigned to the wrong field, return
the record for repair; do not silently select a different passage. Validators
may reject malformed output but may not change its scientific decision.

## Human boundary

Model outputs remain provisional. All disagreements, unresolved retrievals,
risk-flagged decisions, and the prespecified consensus-exclusion sample require
the human review defined by the Stage 3 contract.
