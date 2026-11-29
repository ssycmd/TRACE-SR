# Migration from v1.2 to v1.3

Version 1.3 changes ordinary database searching from an optional primary-plus-supplemental pair to one logical primary strategy translated once per database.

## New reviews that have not executed a search

1. Preserve the approved Gate 1 package.
2. Generate the single proposed primary strategy and use the v1.3 adjustment prompt.
3. Record the final response using the v1.3 `search-block-selection.json` schema.
4. Replace any unexecuted draft supplemental query with the final one-strategy plan. Keep the draft in version history if it was previously reviewed; do not execute it.
5. Freeze and execute one primary translation per database source.

## Reviews with one or more searches already executed under v1.2

- Do not delete raw exports, run logs, deduplication provenance, or PRISMA counts.
- Do not relabel a supplemental run as though it had always been the primary strategy.
- Continue the review under the frozen v1.2 search contract, or create a dated protocol amendment explaining the switch to v1.3 for future updates.
- When amending, identify which prior runs remain part of the evidence corpus and how overlapping records will be deduplicated. The v1.3 one-run rule applies prospectively to each newly executed database source/version.
- Report the transition in the methods and amendment log. The token-saving rationale is operational, not a scientific reason to discard already identified records.

## Validation and benchmarking

Do not rewrite completed v1.2 benchmark inputs or outputs. Treat v1.2 and v1.3 as separate workflow versions and compare them only after each run is frozen.
