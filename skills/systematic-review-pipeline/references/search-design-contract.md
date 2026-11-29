# Search design contract v1.3

## Inputs

Search construction starts only from a verified `stage2-handoff.json` whose Gate 1 and rulebook hashes match the approved package. The handoff fixes meaning; it does not dictate syntax.

## One-strategy default and researcher adjustment

Construct one sensitivity-oriented primary strategy from the verified Gate 1 handoff. Do not generate a paired supplemental precise strategy, alternative Boolean version, or multiple block combinations during an ordinary review.

Before database translation, show the PI:

1. the proposed single logical strategy;
2. the proposed P, I/E, C, O, design/time/setting, and other blocks;
3. a concise explanation of the expected sensitivity/precision effect of each selected or omitted block; and
4. this adjustment prompt: **Does this search strategy need adjustment? If yes, how should it change, and which P, I/E, C, O, design/time/setting, or other elements should be included?**

If the PI says no adjustment is needed, adopt the proposed strategy without requiring another block-by-block questionnaire. If the PI requests a change, revise the same strategy and show the revised final form for approval. Do not create an extra strategy from the rejected version. Record the system proposal, whether adjustment was requested, the request, the final selected blocks, omission reasons, and approval in `search-block-selection.json`.

The default recommendation is the smallest set of blocks that identifies the target evidence sensitively. Comparator, outcome, time, and design blocks are not automatically included or excluded; their use depends on the review question and PI adjustment. Search ablation belongs to workflow validation unless prospectively specified.

## Term-candidate ledger

Expand each block in this order:

1. approved Gate 1 seed terms;
2. controlled vocabulary (MeSH/Emtree or database equivalent);
3. acronyms and expanded forms;
4. spelling, hyphenation, and morphology variants;
5. class members or named agents when relevant;
6. terminology found in prespecified sentinel studies;
7. terminology found in eligible prior reviews;
8. human peer-review additions or corrections.

One JSONL row represents one term candidate. Record provenance, database applicability, decision, reason, and human-review status. Keep rejected terms in the ledger. `defer` and `pending` block freezing.

## Translation and peer review

Within a concept, combine synonyms with OR. Combine selected concepts with AND. Avoid NOT unless the human reviewer documents why the excluded concept cannot remove eligible evidence. Translate proximity, truncation, phrase, field, heading-explosion, and publication-type syntax for each database/platform/interface. Each database receives exactly one translation of the same approved logical primary strategy.

Each exact query receives a PRESS-style checklist covering concept translation, controlled vocabulary, free text, Boolean/proximity logic, syntax/field codes, limits/filters, NOT, spelling/acronyms, and sentinel recall. Corrections occur before final query freeze and are preserved in the review record.

## Execution boundary

Execute one frozen primary query per database/platform/source. A corrected query replaces its draft before freeze; it is not executed as an additional search. A post-freeze substantive change requires a dated amendment and supersedes the prior query rather than being silently unioned as a parallel strategy.

Backward/forward citation searching, prior-review reference checking, trial-register searching, and other non-database discovery methods remain separately logged omission-checking modules. They do not authorize a second primary/supplemental database-query pair.

## Sentinel validation

Prespecify sentinel studies before checking query performance. Record whether every database query retrieves every sentinel expected to be indexed there. A miss blocks freeze until corrected or governed by a dated protocol exception. A hit shows that the query can retrieve known key evidence; it does not demonstrate completeness.
