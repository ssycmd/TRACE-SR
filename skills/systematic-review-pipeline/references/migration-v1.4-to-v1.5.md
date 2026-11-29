# Migration from v1.4 to v1.5

Preserve every v1.4 pass output and its original provenance. Do not add model
metadata to deterministic adapter decisions or convert them into v1.5 model
outputs. Such runs remain valid only as rule-based implementation tests.

To obtain a v1.5 Stage 3 result, create a new run ID from the unchanged frozen
corpus, rulebook, and pass prompts. Let `run_stage3.py prepare` create one-record
model requests. Execute A1 and A2 independently with an actual model, save raw
responses and inference events, then register the passes. Derive all ablation
arms from these same frozen A1 and A2 outputs.

If the reference answer was sealed in v1.4, keep it sealed throughout the new
passes. Compare against older runs or a reference standard only after v1.5
outputs and their provenance audits are frozen.
