# Executable basic pairwise MA — v1.6.1

Scope: independent two-arm parallel RCT endpoint data, one approved comparison/outcome/time window/population per run. SR remains the primary workflow. Stage 1–4 are unchanged. Do not execute NMA, IPD, network ranking, regression, complex dependence, specialized rare-event models or nonrandomized evidence pooling through this runner.

## Supported methods and inputs

- Binary raw arm data: OR, RR and RD. OR/RR are analyzed on log scale and back-transformed. All 2×2 cells must be strictly positive in this bounded release. No implicit continuity correction or silent double-zero exclusion.
- Continuous raw arm data: MD and standardized mean difference (Hedges g with exact small-sample correction, metafor `vtype="LS"`). Use SD, not SE; only independent endpoint values. For MD all scales/units must agree; SMD requires a clinically justified common construct and consistent direction.
- Generic inverse-variance common-effect (`FE`) and random-effects (`DL` or `REML`); every run explicitly specifies the estimator and normal-z 95% CI. These are not Mantel–Haenszel, Peto or HKSJ estimates. Small-k uncertainty and sensitivity to model choice must be reported. This release does not claim that one estimator is universally preferable.
- Minimum two independent studies. Duplicate study IDs, multi-arm dependence/shared controls, differing comparisons/time windows/populations, adjusted estimates, unsupported designs and invalid counts/SDs block execution. Pooling decisions remain scientific judgments; software checks do not establish clinical comparability.

R and metafor are external dependencies, installed explicitly by the operator. The package never auto-installs them. Release-validated environment: R 4.4.2 / metafor 4.8.0. Other versions are recorded with a warning and should rerun `validate_pairwise.py`. RStudio is not required. Python runner and validation use only the standard library.

## Plan, verification and execution

Use `pairwise-plan.schema.json` and `pairwise-input.schema.json`. Production plans require named/datestamped PI approval, precise effect direction and an input provenance audit reference. Each row requires genuine human value/quote confirmation, ready status and an exact `source_fields` mapping. The runner verifies that mapped numbers equal the audited values and that totals are arm-specific, from the intended study and population. Do not insert a registry total, overall total, planned sample size or an adjusted effect into a raw-arm field.

For a worked, nonclinical fixture and numerical validation:

```
python3 scripts/validate_pairwise.py --out-dir /path/to/new-validation-folder
```

To execute a verified review subset:

```
python3 scripts/run_pairwise.py --input pairwise-input.jsonl --plan pairwise-plan.json --source-root PROJECT --out-dir NEW-OUTPUT
```

Use a new output folder per scenario to preserve evidence. Invalid input returns code 2, failed R backend code 3; successful computation is code 0 and still requires scientific interpretation. `synthetic_validation` and `published_benchmark` modes require explicit fixture labels and cannot masquerade as human-verified clinical data. Run mode is present in results and plots. Do not use a validation mode to bypass production verification for a real review.

## Outputs

Study effects/variances/weights CSV, pooled effect/95% CI, Q and p-value, tau², I²/H², `results.json`, R model object, PDF and SVG forest plots, model summary, full `sessionInfo`, actual versions, input/plan copies, logs and hash manifest. Ratio plots use log-spaced axes labeled in ratio units. SVG is generated from the same numerical results using Python, avoiding a dependency on headless Cairo/X11; PDF uses R graphics. Input study counts and required artifacts are checked after execution.

I² follows metafor's model-based definition; it is not necessarily the simple Q formula in random-effects fits. Tau² is on the working effect scale (log scale for OR/RR). Confidence intervals are normal approximations; tiny p-values, nonsignificance or a high I² do not independently determine the conclusion. Interpret source definitions, RoB, certainty and clinical magnitude. Subgroup, sensitivity and publication-bias requests beyond this runner are recorded for the researcher, rather than silently adding methods.

## Validation evidence

`validate_pairwise.py` runs five measures × three estimators, compares study effects/variances with separately coded Python formulae, pooled effects/SE/CI/tau²/Q/I² with inverse-variance FE/DL or a separately optimized REML likelihood, and verifies the official 13-trial BCG example against published rounded outputs. The release report records tolerances. This is numerical/software validation, not an empirical clinical extraction accuracy study.

Method references: https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-10 ; https://wviechtb.github.io/metafor/reference/escalc.html ; https://wviechtb.github.io/metafor/reference/rma.uni.html .

## v1.7.0 integrated execution modes

Use `stage56_workflow.py` for the ordered sidecar workflow and independent approval dimensions. `run_pairwise.py` additionally accepts `review` and `simulation` with dated calculation permission, a structurally valid current source audit, and exact per-number mapping; no fabricated human signatures or validation-fixture labels are needed. Output mode/status and plot title remain explicit. These modes never confer formal freeze. Production retains actual source confirmation, ready audit and per-number source checks. Unique-patient outcomes cannot be replaced by event occurrences, lesions or percentages. Source time-window checks apply when per-trial `source_time_window` is supplied.
