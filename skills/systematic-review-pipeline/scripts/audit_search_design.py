#!/usr/bin/env python3
"""Audit PI block selection, term provenance, PRESS review, and sentinel recall."""

import argparse, csv, hashlib, json
from pathlib import Path

ORDER={name:index for index,name in enumerate(["gate1_seed","controlled_vocabulary","acronym","spelling_variant","class_member","sentinel_terminology","prior_review_terminology","human_peer_review"])}

def sha(text): return hashlib.sha256(text.encode("utf-8")).hexdigest()
def jsonl(path): return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
def resolve(plan_path,value):
    path=Path(value).expanduser()
    return path if path.is_absolute() else (plan_path.parent/path).resolve()

def main():
    p=argparse.ArgumentParser(); p.add_argument("--plan",required=True,type=Path); p.add_argument("--out-dir",required=True,type=Path); a=p.parse_args()
    plan=json.loads(a.plan.read_text(encoding="utf-8")); flags=[]
    def flag(code,detail="",item=""): flags.append({"item_id":item,"severity":"BLOCK","code":code,"detail":detail})
    paths={key:resolve(a.plan,plan.get(key,"")) for key in ("block_selection_file","term_ledger_file","peer_review_file","sentinel_validation_file")}
    for key,path in paths.items():
        if not path.is_file(): flag("MISSING_SEARCH_DESIGN_ARTIFACT",str(path),key)
    if flags:
        block={}; ledger=[]; reviews=[]; sentinels=[]
    else:
        block=json.loads(paths["block_selection_file"].read_text(encoding="utf-8")); ledger=jsonl(paths["term_ledger_file"]); reviews=jsonl(paths["peer_review_file"]); sentinels=jsonl(paths["sentinel_validation_file"])
    plan_block_rows=plan.get("concept_blocks",[]); plan_blocks={x.get("block_id") for x in plan_block_rows}; available_list=block.get("available_blocks") or []; proposed_list=block.get("system_proposed_blocks") or []; selected_list=block.get("selected_blocks") or []; omitted_rows=block.get("omitted_blocks") or []
    available=set(available_list); proposed=set(proposed_list); selected=set(selected_list); omitted={x.get("block_id") for x in omitted_rows}
    if None in plan_blocks or len(plan_blocks)!=len(plan_block_rows): flag("DUPLICATE_OR_MISSING_PLAN_BLOCK_ID")
    if len(available)!=len(available_list) or len(proposed)!=len(proposed_list) or len(selected)!=len(selected_list) or len(omitted)!=len(omitted_rows): flag("DUPLICATE_SEARCH_BLOCK_SELECTION")
    if not proposed or not proposed.issubset(available): flag("INVALID_SYSTEM_PROPOSED_BLOCKS",f"proposed={sorted(proposed)} available={sorted(available)}")
    if not selected: flag("NO_PRIMARY_SEARCH_BLOCK_SELECTED")
    if block.get("strategy_mode")!="single_primary": flag("INVALID_STRATEGY_MODE",str(block.get("strategy_mode")))
    adjustment_requested=block.get("adjustment_requested")
    adjustment_request=block.get("adjustment_request")
    if not isinstance(adjustment_requested,bool): flag("MISSING_ADJUSTMENT_RESPONSE")
    if adjustment_requested is True and not str(adjustment_request or "").strip(): flag("ADJUSTMENT_REQUEST_WITHOUT_INSTRUCTIONS")
    if adjustment_requested is False and adjustment_request not in {None,""}: flag("UNREQUESTED_ADJUSTMENT_TEXT")
    if adjustment_requested is False and selected!=proposed: flag("UNDECLARED_CHANGE_FROM_SYSTEM_PROPOSAL",f"proposed={sorted(proposed)} selected={sorted(selected)}")
    if not block.get("sensitivity_warning"): flag("MISSING_SEARCH_SENSITIVITY_WARNING")
    for row in omitted_rows:
        if not row.get("reason"): flag("OMITTED_BLOCK_WITHOUT_REASON","",str(row.get("block_id")))
    if plan_blocks!=available: flag("BLOCK_UNIVERSE_MISMATCH",f"plan={sorted(plan_blocks)} selection={sorted(available)}")
    if selected & omitted or selected|omitted!=available: flag("BLOCK_SELECTION_NOT_EXHAUSTIVE",f"selected={sorted(selected)} omitted={sorted(omitted)}")
    approval=block.get("pi_approval") or {}
    if not approval.get("approved") or not approval.get("reviewer_id") or not approval.get("timestamp"): flag("BLOCK_SELECTION_NOT_PI_APPROVED")
    term_ids=set(); last_by_block={}; included_by_block={}
    for row in ledger:
        tid=row.get("term_id"); bid=row.get("block_id"); step=row.get("expansion_step")
        if not tid or tid in term_ids: flag("DUPLICATE_OR_MISSING_TERM_ID",str(tid)); continue
        term_ids.add(tid)
        if bid not in plan_blocks: flag("TERM_UNKNOWN_BLOCK",str(bid),tid)
        if row.get("decision") not in {"include","reject","defer"}: flag("INVALID_TERM_DECISION",str(row.get("decision")),tid)
        if row.get("decision")=="defer": flag("DEFERRED_TERM_AT_FREEZE","",tid)
        if row.get("human_review_status") not in {"human_verified","human_corrected"} or not row.get("reviewer_id"): flag("TERM_NOT_HUMAN_REVIEWED","",tid)
        if not row.get("decision_reason"): flag("TERM_WITHOUT_DECISION_REASON","",tid)
        if not row.get("database_applicability"): flag("TERM_WITHOUT_DATABASE_APPLICABILITY","",tid)
        source=row.get("source") or {}
        if not source.get("source_type") or not source.get("source_id"): flag("TERM_WITHOUT_SOURCE_PROVENANCE","",tid)
        if step not in ORDER: flag("UNKNOWN_TERM_EXPANSION_STEP",str(step),tid)
        position=ORDER.get(step,-1)
        if position<last_by_block.get(bid,-1): flag("TERM_EXPANSION_ORDER_VIOLATION",step,tid)
        last_by_block[bid]=max(position,last_by_block.get(bid,-1))
        if row.get("decision")=="include": included_by_block.setdefault(bid,set()).add(str(row.get("term") or "").casefold())
    for concept in plan_block_rows:
        bid=concept.get("block_id")
        if bid not in selected: continue
        expected={str(x).casefold() for x in concept.get("free_text_terms",[])}|{str(x.get("term") or "").casefold() for x in concept.get("controlled_terms",[])}
        missing=expected-included_by_block.get(bid,set())
        if missing: flag("PLAN_TERM_NOT_IN_LEDGER",",".join(sorted(missing)),bid)
        if not included_by_block.get(bid): flag("SELECTED_BLOCK_WITHOUT_INCLUDED_TERMS","",bid)
    translation_rows=plan.get("translations",[]); translations={x.get("source_id"):x for x in translation_rows}; review_by_source={x.get("source_id"):x for x in reviews}
    if not translation_rows: flag("NO_DATABASE_TRANSLATIONS")
    if None in translations or len(translations)!=len(translation_rows): flag("DUPLICATE_OR_MISSING_TRANSLATION_SOURCE")
    if len(review_by_source)!=len(reviews): flag("DUPLICATE_PEER_REVIEW_SOURCE")
    for sid,translation in translations.items():
        if translation.get("query_role")!="primary_search": flag("NONPRIMARY_QUERY_ROLE",str(translation.get("query_role")),sid)
        if translation.get("strategy_id")!="PRIMARY": flag("NONCANONICAL_PRIMARY_STRATEGY_ID",str(translation.get("strategy_id")),sid)
        if set(translation.get("query_blocks") or [])!=selected: flag("PRIMARY_QUERY_BLOCKS_DIFFER_FROM_PI_SELECTION","",sid)
        qhash=sha(str(translation.get("exact_query") or "")); review=review_by_source.get(sid)
        if not review: flag("MISSING_PRESS_REVIEW","",sid); continue
        if review.get("query_sha256")!=qhash: flag("PRESS_QUERY_HASH_MISMATCH","",sid)
        if review.get("overall_status") not in {"human_verified","human_corrected"}: flag("PRESS_REVIEW_NOT_APPROVED","",sid)
        required={"concept_translation","controlled_vocabulary","free_text","boolean_and_proximity","syntax_and_field_codes","limits_and_filters","not_operator","spelling_and_acronyms","sentinel_recall"}
        checks=review.get("checks") or {}
        if required-set(checks.keys()): flag("PRESS_CHECKLIST_INCOMPLETE",",".join(sorted(required-set(checks.keys()))),sid)
        if any(value not in {"pass","corrected","not_applicable"} for value in checks.values()): flag("PRESS_CHECKLIST_HAS_INVALID_RESULT","",sid)
        if not review.get("reviewer_id") or not review.get("reviewed_at"): flag("PRESS_REVIEWER_METADATA_INCOMPLETE","",sid)
    sentinel_sources=set(); sentinel_ids=set()
    for row in sentinels:
        sid=row.get("source_id"); sentinel_id=str(row.get("sentinel_id") or ""); sentinel_sources.add(sid)
        if not sentinel_id or sentinel_id in sentinel_ids: flag("DUPLICATE_OR_MISSING_SENTINEL_ID","",sentinel_id)
        sentinel_ids.add(sentinel_id)
        if sid not in translations: flag("SENTINEL_UNKNOWN_SOURCE",str(sid),str(row.get("sentinel_id")))
        if row.get("prespecified_before_validation") is not True: flag("SENTINEL_NOT_PRESPECIFIED","",str(row.get("sentinel_id")))
        if row.get("query_hit") is not True: flag("SENTINEL_NOT_RETRIEVED",str(row.get("failure_explanation") or ""),str(row.get("sentinel_id")))
        if not row.get("expected_identifier") or not row.get("verification_method") or not row.get("verified_by") or not row.get("verified_at"): flag("SENTINEL_VERIFICATION_METADATA_INCOMPLETE","",sentinel_id)
    for sid in translations:
        if sid not in sentinel_sources: flag("SOURCE_WITHOUT_SENTINEL_VALIDATION","",sid)
    a.out_dir.mkdir(parents=True,exist_ok=True)
    with (a.out_dir/"search_design_flags.csv").open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=["item_id","severity","code","detail"]); writer.writeheader(); writer.writerows(flags)
    summary={"concept_blocks":len(plan_blocks),"selected_blocks":sorted(selected),"term_candidates":len(ledger),"translations":len(translations),"peer_reviews":len(reviews),"sentinel_tests":len(sentinels),"blocking_flags":len(flags),"search_design_freeze_allowed":not flags}
    (a.out_dir/"search_design_summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8"); print(json.dumps(summary,indent=2)); return 0 if not flags else 2

if __name__=="__main__": raise SystemExit(main())
