# Human–AI SRMA Workflow v1.8.0

## Citation:

If you use TRACE-SR in your research, please cite our preprint:

TRACE-SR: A Transparent, Reproducible, and Auditable Human-in-the-Loop Agentic Framework for Systematic Evidence Synthesis: Development and Multi-Stage Validation.

MetaArXiv. 2026.
https://doi.org/10.31222/osf.io/j9dv7_v1


> v1.8.0 intentionally updates Stage4 and Stage5 source controls: PubMed-first retrieval, immutable candidate accounting, per-download identity links, no primary Stage4 citation_context, verbatim-reference lookup and mandatory supplement search/review. Stage1-3 are unchanged. Earlier notes about Stage1-4 preservation describe earlier releases only. See RELEASE_NOTES_v1.8.0.zh-TW.md and references/stage45-source-controls.md in the pipeline skill.

> v1.7.0 integrates ordered Stage5-6 execution, batch review, independent approval dimensions, explicit production/review/simulation modes, source audit, pairwise models/forests, GRADE/SoF and checklist handoff. Stage1-4 are unchanged. See [release notes](RELEASE_NOTES_v1.7.0.zh-TW.md) and the [controller contract](skills/systematic-review-pipeline/references/stage56-workflow-contract.md).

> v1.6.1 adds an executable, numerically validated basic pairwise R/metafor runner, corrected analysis-ready freeze checks, and publication-first text/Table 1 extraction reconciliation. See [v1.6.1 release notes](RELEASE_NOTES_v1.6.1.zh-TW.md). Stage 1–4 remain v1.5.1.

> v1.6.0: SR-first Stage 5–6 update; Stage 1–4 preserved from v1.5.1. See [release notes](RELEASE_NOTES_v1.6.0.zh-TW.md) for reporting profiles, supported item indexes, extension import requirements, statistic annotations and bounded MA handoff. v1.6.0 had no executable MA backend; v1.6.1 adds the bounded external R/metafor runner.

An installable Codex package for a six-gate, provenance-preserving human–AI systematic review and meta-analysis workflow.

This package contains two coordinated skills:

- `systematic-review-question-refiner`: standardized Gate 1 questionnaire, PICO/PECO operationalization, closed-world eligibility rulebook, PI approval, immutable freeze, and a hashed Stage 2 handoff.
- `systematic-review-pipeline`: one PI-adjustable primary search strategy translated once per database, term provenance, PRESS/sentinel validation, mandatory prior-review reference checking when applicable, cluster-safe human-reviewed deduplication, independent A1/A2 screening with article-type conflict safeguards and criterion-level evidence anchors, operational human adjudication, full-text eligibility, omission audit, extraction, synthesis, PRISMA reporting, and verified handoff.

Version 1.5.0 requires real per-record LLM inference and raw-response provenance for model-assisted Stage 3 screening. Deterministic adapters may prepare and validate data but cannot make or impersonate model eligibility judgments. Version 1.4.0 added risk-aware article-type routing and citation-context auditing.

## Documentation languages

- [繁體中文使用說明](README.zh-TW.md)
- [English user guide](README.en.md)

## Quick verification

```bash
python3 scripts/verify_bundle.py
```

## Safe direct installation

Preview first:

```bash
python3 scripts/install_skills.py --dry-run
```

Install into the current user's Codex skills directory:

```bash
python3 scripts/install_skills.py
```

The installer refuses to overwrite an existing skill unless `--replace` is explicitly supplied. Replacement creates a timestamped backup first.

## Important boundary

Installing the package does not transfer database subscriptions, institutional network access, browser sessions, API keys, or copyrighted full-text articles. Human decisions required by the workflow remain human responsibilities.


> v1.7.1 adds concurrent additional-method decisions and source-linked NMA/IPD/other-method handoff plans, without advanced execution. See RELEASE_NOTES_v1.7.1.zh-TW.md.
