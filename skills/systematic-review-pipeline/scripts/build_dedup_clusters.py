#!/usr/bin/env python3
"""Build transitive exact-report duplicate clusters after human pair review."""

import argparse, hashlib, json
from pathlib import Path

def load(path,key):
    rows={}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        row=json.loads(line); value=str(row.get(key) or "")
        if not value or value in rows: raise SystemExit(f"Missing or duplicate {key}: {value}")
        rows[value]=row
    return rows

def main():
    p=argparse.ArgumentParser(); p.add_argument("--records",required=True,type=Path); p.add_argument("--candidates",required=True,type=Path); p.add_argument("--pair-decisions",required=True,type=Path); p.add_argument("--out",required=True,type=Path); a=p.parse_args()
    records=load(a.records,"record_id"); candidates=load(a.candidates,"candidate_id"); decisions=load(a.pair_decisions,"candidate_id")
    if set(candidates)!=set(decisions): raise SystemExit("Every candidate pair requires exactly one human decision before clustering")
    parent={rid:rid for rid in records}
    def find(x):
        while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
        return x
    def union(x,y):
        x,y=find(x),find(y)
        if x!=y: parent[y]=x
    for cid,candidate in candidates.items():
        decision=decisions[cid]
        if decision.get("human_verified") is not True or not decision.get("reviewer_id"): raise SystemExit(f"Pair decision not human verified: {cid}")
        if decision.get("decision")=="confirmed_duplicate": union(candidate["record_id_a"],candidate["record_id_b"])
        elif decision.get("decision") not in {"same_study_distinct_report","not_duplicate","uncertain"}: raise SystemExit(f"Invalid pair decision: {cid}")
    groups={}
    for rid in records: groups.setdefault(find(rid),[]).append(rid)
    clusters=[]
    for members in sorted((sorted(x) for x in groups.values() if len(x)>1),key=lambda x:x[0]):
        cluster_id="DCL-"+hashlib.sha256("|".join(members).encode()).hexdigest()[:16]
        clusters.append({"cluster_id":cluster_id,"member_record_ids":members,"member_count":len(members),"status":"awaiting_human_canonical_selection","generator_version":"1.2.0"})
    a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_text("".join(json.dumps(x)+"\n" for x in clusters),encoding="utf-8")
    print(json.dumps({"confirmed_duplicate_clusters":len(clusters),"records_in_clusters":sum(x["member_count"] for x in clusters),"raw_records_removed":0},indent=2)); return 0

if __name__=="__main__": raise SystemExit(main())
