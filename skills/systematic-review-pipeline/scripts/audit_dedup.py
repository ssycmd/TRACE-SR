#!/usr/bin/env python3
"""Audit pair and cluster decisions, derive a non-destructive corpus, and run a fixed-point duplicate check."""

import argparse, csv, json, re, unicodedata
from pathlib import Path

def norm(value):
    value=unicodedata.normalize("NFKD",str(value or "")).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+"," ",value).strip()

def load(path,key):
    rows={}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        row=json.loads(line); value=str(row.get(key) or "")
        if not value or value in rows: raise SystemExit(f"Missing or duplicate {key}: {value}")
        rows[value]=row
    return rows

def pair_key(a,b): return tuple(sorted((a,b)))

def main():
    p=argparse.ArgumentParser(); p.add_argument("--records",required=True,type=Path); p.add_argument("--candidates",required=True,type=Path); p.add_argument("--pair-decisions",required=True,type=Path); p.add_argument("--clusters",required=True,type=Path); p.add_argument("--cluster-decisions",required=True,type=Path); p.add_argument("--out-dir",required=True,type=Path); a=p.parse_args()
    records=load(a.records,"record_id"); candidates=load(a.candidates,"candidate_id"); pairs=load(a.pair_decisions,"candidate_id"); clusters=load(a.clusters,"cluster_id"); cluster_decisions=load(a.cluster_decisions,"cluster_id"); flags=[]
    def flag(code,detail="",item=""): flags.append({"item_id":item,"severity":"BLOCK","code":code,"detail":detail})
    if set(candidates)!=set(pairs): flag("PAIR_DECISION_SET_MISMATCH",f"candidates={len(candidates)} decisions={len(pairs)}")
    exempt=set(); study_links=[]
    for cid,candidate in candidates.items():
        decision=pairs.get(cid)
        if not decision: continue
        members={candidate["record_id_a"],candidate["record_id_b"]}
        if decision.get("human_verified") is not True or not decision.get("reviewer_id"): flag("PAIR_NOT_HUMAN_VERIFIED","",cid)
        kind=decision.get("decision")
        if kind=="confirmed_duplicate":
            if decision.get("canonical_record_id") not in members and decision.get("canonical_record_id") is not None: flag("PAIR_CANONICAL_MUST_BE_NULL_OR_MEMBER","",cid)
        elif kind=="same_study_distinct_report":
            exempt.add(pair_key(*members)); study_links.append({"record_id_a":candidate["record_id_a"],"record_id_b":candidate["record_id_b"],"relationship":"same_study_distinct_report","proposed_study_id":decision.get("proposed_study_id"),"human_verified":True})
        elif kind not in {"not_duplicate","uncertain"}: flag("INVALID_PAIR_DECISION",str(kind),cid)
    retained=set(records); linkage=[]; seen_members=set()
    if set(clusters)!=set(cluster_decisions): flag("CLUSTER_DECISION_SET_MISMATCH",f"clusters={len(clusters)} decisions={len(cluster_decisions)}")
    for cluster_id,cluster in clusters.items():
        decision=cluster_decisions.get(cluster_id)
        members=set(cluster.get("member_record_ids") or [])
        if len(members)<2 or not members.issubset(records): flag("INVALID_CLUSTER_MEMBERS",",".join(sorted(members)),cluster_id); continue
        overlap=seen_members & members
        if overlap: flag("OVERLAPPING_DUPLICATE_CLUSTERS",",".join(sorted(overlap)),cluster_id)
        seen_members |= members
        if not decision: continue
        if decision.get("human_verified") is not True or not decision.get("reviewer_id"): flag("CLUSTER_NOT_HUMAN_VERIFIED","",cluster_id)
        if set(decision.get("member_record_ids") or [])!=members: flag("CLUSTER_MEMBERS_CHANGED","",cluster_id)
        canonical=decision.get("canonical_record_id")
        if canonical not in members: flag("INVALID_CLUSTER_CANONICAL",str(canonical),cluster_id); continue
        for rid in sorted(members):
            disposition="retained_canonical" if rid==canonical else "linked_exact_duplicate"
            linkage.append({"cluster_id":cluster_id,"record_id":rid,"canonical_record_id":canonical,"disposition":disposition})
            if rid!=canonical: retained.discard(rid)
    retained_rows=[records[rid] for rid in records if rid in retained]
    for index,left in enumerate(retained_rows):
        for right in retained_rows[index+1:]:
            if pair_key(left["record_id"],right["record_id"]) in exempt: continue
            strong=[]
            for key in ("doi","pmid"):
                if norm(left.get(key)) and norm(left.get(key))==norm(right.get(key)): strong.append(key)
            if norm(left.get("title")) and norm(left.get("title"))==norm(right.get("title")) and str(left.get("year") or "")==str(right.get("year") or ""): strong.append("normalized_title_year")
            if strong: flag("RESIDUAL_STRONG_DUPLICATE",f"{left['record_id']}|{right['record_id']} methods={','.join(strong)}")
    a.out_dir.mkdir(parents=True,exist_ok=True)
    with (a.out_dir/"dedup_flags.csv").open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=["item_id","severity","code","detail"]); writer.writeheader(); writer.writerows(flags)
    (a.out_dir/"dedup_linkage.jsonl").write_text("".join(json.dumps(x)+"\n" for x in linkage),encoding="utf-8")
    (a.out_dir/"study_report_links.jsonl").write_text("".join(json.dumps(x)+"\n" for x in study_links),encoding="utf-8")
    (a.out_dir/"screening_corpus.jsonl").write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in retained_rows),encoding="utf-8")
    summary={"raw_records":len(records),"candidate_pairs":len(candidates),"confirmed_duplicate_clusters":len(clusters),"derived_screening_records":len(retained),"same_study_distinct_report_pairs":len(study_links),"blocking_flags":len(flags),"fixed_point_passed":not any(x["code"]=="RESIDUAL_STRONG_DUPLICATE" for x in flags),"dedup_freeze_allowed":not flags,"raw_records_deleted":0}
    (a.out_dir/"dedup_summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8"); print(json.dumps(summary,indent=2)); return 0 if not flags else 2

if __name__=="__main__": raise SystemExit(main())
