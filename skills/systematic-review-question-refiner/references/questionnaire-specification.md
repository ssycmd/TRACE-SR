# Standardized Stage 1 questionnaire specification

This is a question bank with mandatory core items, not a fixed one-page form. Ask in manageable rounds, but resolve every applicable mandatory item before Gate 1 approval.

## Question record fields

For each material question preserve `question_id`, `domain`, `question_text`, `why_it_matters`, `applies_if`, `response_type`, `allowed_options`, `recommended_default`, `default_rationale`, `downstream_effect`, `pi_response`, `ai_interpretation`, `resolution_status`, and `requires_follow_up`.

Allowed resolution states are `resolved`, `unresolved`, and `not_applicable`.

## Mandatory core questionnaire

### INTENT-01 Review aim and decision
What decision, uncertainty, or evidence gap should the review address, and who will use the result?

### INTENT-02 Review type and framework
Select the primary review type: intervention, exposure/etiology, diagnostic accuracy, prognosis/prediction, prevalence/incidence, qualitative, reporting/representation, or mixed.

### INTENT-03 Synthesis intent
Is meta-analysis required, optional where compatible data permit, or outside scope? Default: systematic review with meta-analysis where clinically and methodologically appropriate.

### POP-01 Condition spectrum
Define the eligible condition, phenotype, stage, severity, score, and clinical presentation. State whether the full spectrum is eligible.

### POP-02 Participant boundaries
Define age, clinical population, prior treatment, comorbidities, and special populations. List justified exclusions.

### POP-03 Diagnostic authority
Specify whether investigator-reported diagnosis is sufficient and whether clinical, laboratory, histologic, imaging, validated code-based, or other criteria are required or extracted.

### POP-04 Mixed-population rule
Choose one: exclude mixed populations; include only separately extractable eligible data; include when an approved proportion threshold is met; include all and stratify; or another explicit rule. Default: separately extractable eligible data are required unless the objective justifies a threshold.

### SCOPE-01 Setting and geography
Define eligible care settings and geographic boundaries. For multinational studies, specify whether separately extractable regional data are required.

### FOCAL-01 Focal concept
Operationally define the intervention, exposure, index test, prognostic factor/model, phenomenon, or reporting construct. Include eligible variants and prohibited adjacent concepts.

### COMP-01 Comparator or reference
Define eligible comparator nodes, reference standard, external benchmark, or why none is required. Fundamentally different comparators remain separate unless combination is justified.

### EST-01 Primary estimand
State one primary estimand or descriptive quantity, including population, contrast, outcome, and time horizon. Label co-primary estimands explicitly.

### OUT-01 Outcome eligibility
Identify outcomes required for review eligibility, outcomes eligible for synthesis, and outcomes that are secondary or exploratory. Do not require outcome reporting unless central to the question.

### OUT-02 Outcome hierarchy
For primary and key secondary outcomes, define accepted instruments or definitions and rules for choosing among multiple measures.

### TIME-01 Time origin and windows
Define index time, intervention or exposure ascertainment window, primary outcome window, secondary windows, and hierarchy when several follow-up times are reported.

### DESIGN-01 Eligible study designs
List eligible designs, how design is verified, and which designs remain separate in synthesis.

### UNIT-01 Eligibility and analysis units
Define the unit of eligibility and unit of analysis. Address cluster, crossover, factorial, adaptive, repeated-measure, and multi-arm designs when applicable.

### REPORT-01 Evidence sources and publication status
Define eligibility of journal articles, registries, conference abstracts, dissertations, regulatory documents, preprints, sponsor reports, protocols, and companion reports.

### REPORT-02 Report-to-study linkage
Treat the study or cohort—not the publication—as the unit of evidence unless another unit is justified. Define linkage identifiers and source-selection rules for each outcome.

### QUANT-01 Review eligibility versus quantitative eligibility
Define minimum information for qualitative inclusion and, separately, meta-analysis. Do not exclude an otherwise eligible study solely because it cannot be pooled.

### LIMIT-01 Date and era
Default: database inception to final search date. If restricted, distinguish recruitment, registration, and publication dates and justify cutoffs.

### LIMIT-02 Language and translation
Default: no language restriction where feasible. Document translation methods and unassessable records.

### HET-01 Prespecified subgroups
Select a limited set of clinically justified effect modifiers. Mark sparse or data-driven analyses exploratory.

### POOL-01 Non-pooling rules
Identify designs, populations, comparators, intervention or exposure timings, outcome definitions, and time windows that must remain separate.

### GOV-01 Human adjudication
Define who resolves borderline choices and who verifies final eligibility and quantitative data.

### GOV-02 Approval and amendments
Record the required approval phrase, version, date, and rules for later amendments.

## Conditional modules

Read `framework-modules.md` and ask only modules triggered by `INTENT-02` or material core answers.

## Completeness rule

Gate 1 may proceed only when all applicable mandatory items are resolved, or the PI explicitly accepts a named unresolved item with its downstream consequence documented.
