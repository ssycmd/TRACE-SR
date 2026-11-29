# Migration from v1.3 to v1.4

Do not rewrite or replace frozen v1.3 Stage 3 outputs. Preserve them as the original run.

For a prospective v1.4 Stage 3 rerun:

1. Create a dated protocol/workflow amendment identifying the article-type routing change.
2. Freeze the same eligible corpus and rulebook, then add the v1.4 `article_type_routing_policy` without changing the scientific PICO.
3. Generate new v1.3 screening-decision rows containing evidence strength, primary-trial signals, and human-review flags.
4. Run both the consensus-exclusion and consensus citation-context sampling workflows.
5. Store the rerun under a new arm/run identifier and compare only after each arm is independently frozen.

A prior result discovered to be an adapter error remains part of the original benchmark record. It may be rescued operationally, but its original A1/A2 decisions must not be silently overwritten.
