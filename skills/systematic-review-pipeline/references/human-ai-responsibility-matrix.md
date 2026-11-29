# Human–AI responsibility matrix

This workflow separates proposal, deterministic validation, scientific judgment, and final authorization. Automation may block an incomplete process, but it cannot confer clinical correctness.

| Stage | AI may do | Deterministic scripts may do | Human reviewer must do | PI must approve |
|---|---|---|---|---|
| Gate 1 | Draft questions, operationalize concepts, identify ambiguities, and prepare the transition brief | Validate required fields, cross-artifact hashes, and closed-world rule coverage | Resolve domain ambiguities when assigned | Final PICO/PECO, criteria, designs, rulebook, Stage 2 handoff, amendments |
| Search | Propose one primary strategy, explain its block trade-offs, record requested adjustments, develop term candidates with provenance, and translate the same strategy once per database | Block supplemental database-query variants; audit the PI adjustment response, term ledger, PRESS checklist, sentinel recall, frozen queries, one run per source, and exports | Peer-review every final translation and term decision | Accept or adjust the proposed strategy and elements; approve scope, limits, sources, access limitations, and deviations |
| Prior-review citation search | Propose seed reviews, extract reference-list candidates, and draft crosswalk matches | Verify plan/run hashes, source snapshots, corpus entry, crosswalk closure, and PRISMA reconciliation | Confirm seed eligibility, review candidate identity/deduplication, and verify crosswalk dispositions | N/A determination, stopping rule, unresolved omissions, and exceptions |
| Deduplication | Propose candidate pairs and explain matching signals | Generate all pairs, build transitive clusters, enforce one canonical per cluster, run fixed-point audit; never delete raw records | Classify every pair and select one canonical report per exact-duplicate cluster | Any exception or bulk disposition |
| Title/abstract | Produce information-isolated provisional A1/A2 decisions with criterion-level evidence | Enforce hashes, exact field offsets, hard exclusions, unresolved taxonomy, and review-mode queue | Adjudicate all disagreements and unresolved rows; audit sampled consensus exclusions | Gate 3 set, review mode, unresolved cases, exceptions |
| Retrieval/full text | Locate lawful copies; make provisional eligibility assessments | Audit retrieval routes, document hashes, criterion coverage, and evidence anchors | Verify final inclusion/exclusion against the report | Gate 4 closure and protocol deviations |
| Extraction/RoB | Extract provisional values and passages; flag conflicts | Check ranges, provenance, duplicate effects, dependencies, and verification status | Verify analysis-ready values and domain judgments | Extraction scope, estimands, RoB/GRADE approach |
| Synthesis/reporting | Draft code, analyses, tables, figures, and prose | Re-run code; verify counts, artifacts, and PRISMA invariants | Check scientific interpretation and source fidelity | Pooling decisions, sensitivity analyses, conclusions, manuscript handoff |

## Nondelegable boundaries

- The PI is the final authority for protocol content, amendments, exceptions, estimands, pooling, and claims.
- A human reviewer—not an AI persona—must confirm duplicate pairs and whole-cluster canonical records, disputed or unresolved screening records, final full-text eligibility, and analysis-ready extraction cells.
- `operational_unblinded` review is an efficiency-oriented verification process. Only a prespecified `benchmark_blinded` review may serve as an independent human reference standard.
- AI outputs remain provisional until the required human verification field is complete.
- Raw records, full texts, prior decisions, and audit histories are never silently deleted or overwritten. A disposition creates linkage and provenance.
- Exact passages may be stored in internal audit artifacts. Public supplements should normally report locations and concise reasons without reproducing copyrighted abstracts or long passages.
- The optional Human-review workbench is not mandatory. The underlying human decisions and verification obligations are mandatory.
