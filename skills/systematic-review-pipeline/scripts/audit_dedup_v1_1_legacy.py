#!/usr/bin/env python3
"""Require human decisions for duplicate candidates and derive a non-destructive corpus."""

import argparse, csv, json
from pathlib import Path


def load(path,key):
    out={}
    with path.open(encoding="utf-8") as h:
        for line in h:
            if not line.strip(): continue
            r=json.loads(line); k=str(r.get(key) or "")
            if not k or k in out: raise SystemExit(f"Missing or duplicate {key}: {k}")
            out[k]=r
    return out


def main():
    p=argparse.ArgumentParser(); p.add_argument("--records",required=True,type=Path); p.add_argument("--candidates",required=True,type=Path); p.add_argument("--decisions",required=True,type=Path); p.add_argument("--out-dir",required=True,type=Path); a=p.parse_args()
    records=load(a.records,"record_id"); candidates=load(a.candidates,"candidate_id"); decisions=load(a.decisions,"candidate_id"); flags=[]; parent={x:x for x in records}; canonical={}
    def find(x):
        while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
        return x
    def union(x,y):
        rx,ry=find(x),find(y)
        if rx!=ry: parent[ry]=rx
    for cid,c in candidates.items():
        d=decisions.get(cid); pair={c["record_id_a"],c["record_id_b"]}
        if not d:
            flags.append({"candidate_id":cid,"severity":"BLOCK","code":"MISSING_HUMAN_DECISION","detail":""}); continue
        if d.get("human_verified") is not True or not d.get("reviewer_id"):
            flags.append({"candidate_id":cid,"severity":"BLOCK","code":"DECISION_NOT_HUMAN_VERIFIED","detail":""}); continue
        if d.get("decision")=="confirmed_duplicate":
            can=d.get("canonical_record_id")
            if can not in pair: flags.append({"candidate_id":cid,"severity":"BLOCK","code":"INVALID_CANONICAL_RECORD","detail":str(can)})
            else: union(*sorted(pair)); canonical[cid]=can
        elif d.get("decision") not in {"not_duplicate","uncertain"}:
            flags.append({"candidate_id":cid,"severity":"BLOCK","code":"INVALID_DECISION","detail":str(d.get("decision"))})
    for cid in decisions:
        if cid not in candidates: flags.append({"candidate_id":cid,"severity":"BLOCK","code":"DECISION_WITHOUT_CANDIDATE","detail":""})
    groups={}
    for rid in records: groups.setdefault(find(rid),[]).append(rid)
    confirmed=[]; retained=set(records)
    for members in groups.values():
        if len(members)==1: continue
        choices={canonical[cid] for cid,c in candidates.items() if cid in canonical and {c["record_id_a"],c["record_id_b"]}.issubset(set(members))}
        if len(choices)>1:
            flags.append({"candidate_id":"","severity":"BLOCK","code":"CONFLICTING_CANONICAL_RECORDS","detail":",".join(sorted(choices))}); continue
        can=next(iter(choices)) if choices else sorted(members)[0]
        for rid in sorted(members):
            confirmed.append({"record_id":rid,"canonical_record_id":can,"disposition":"retained_canonical" if rid==can else "linked_duplicate"})
            if rid!=can: retained.discard(rid)
    a.out_dir.mkdir(parents=True,exist_ok=True)
    with (a.out_dir/"dedup_flags.csv").open("w",encoding="utf-8",newline="") as h:
        w=csv.DictWriter(h,fieldnames=["candidate_id","severity","code","detail"]); w.writeheader(); w.writerows(flags)
    (a.out_dir/"dedup_linkage.jsonl").write_text("".join(json.dumps(x)+"\n" for x in confirmed),encoding="utf-8")
    (a.out_dir/"screening_corpus.jsonl").write_text("".join(json.dumps(records[x],ensure_ascii=False)+"\n" for x in records if x in retained),encoding="utf-8")
    summary={"raw_records":len(records),"candidate_pairs":len(candidates),"human_decisions":len(decisions),"derived_screening_records":len(retained),"blocking_flags":len(flags),"dedup_freeze_allowed":not flags,"raw_records_deleted":0}
    (a.out_dir/"dedup_summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8"); print(json.dumps(summary,indent=2)); return 0 if not flags else 2


if __name__=="__main__": raise SystemExit(main())
