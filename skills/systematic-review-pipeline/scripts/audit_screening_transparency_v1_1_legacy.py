#!/usr/bin/env python3
"""Audit dual-pass title/abstract screening, including quote-to-record provenance."""

import argparse, csv, hashlib, json, re
from collections import Counter
from pathlib import Path

REQUIRED={"run_id","pass_id","record_id","input_record_sha256","decision","decision_basis","primary_rule_id","secondary_rule_ids","evidence_field","evidence_excerpt","evidence_anchors","rationale","confidence","reviewer_type","reviewer_id","model_name","model_version","prompt_version","prompt_sha256","rulebook_version","rulebook_sha256","visible_fields","a1_output_visible","reference_answer_state","decision_timestamp","verification_status"}
DECISIONS={"retrieve","exclude","citation_context","unresolved_retrieve"}; CONFIDENCE={"low","moderate","high"}

def canonical_hash(row): return hashlib.sha256(json.dumps(row,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def normalized(x): return re.sub(r"\s+"," ",str(x or "")).strip().casefold()

def read_jsonl(path,label,flags):
    rows={}
    with path.open(encoding="utf-8") as h:
        for n,line in enumerate(h,1):
            if not line.strip(): continue
            try: row=json.loads(line)
            except json.JSONDecodeError as exc:
                flags.append({"record_id":"","severity":"BLOCK","code":"INVALID_JSON","detail":f"{label}:{n}:{exc}"}); continue
            rid=str(row.get("record_id") or "").strip()
            if not rid: flags.append({"record_id":"","severity":"BLOCK","code":"MISSING_RECORD_ID","detail":f"{label}:{n}"}); continue
            if rid in rows: flags.append({"record_id":rid,"severity":"BLOCK","code":"DUPLICATE_RECORD_ID","detail":label})
            rows[rid]=row
    return rows

def source_text(record,field):
    if field=="identifier":
        vals=[]
        for k in ("doi","pmid","registry_id","identifier","identifiers"):
            v=record.get(k)
            if isinstance(v,dict): vals.extend(str(x) for x in v.values())
            elif isinstance(v,list): vals.extend(str(x) for x in v)
            elif v is not None: vals.append(str(v))
        return " ".join(vals)
    value=record.get(field)
    if isinstance(value,list): return " ".join(str(x) for x in value)
    return str(value or "")

def flag(flags,rid,code,detail=""): flags.append({"record_id":rid,"severity":"BLOCK","code":code,"detail":detail})

def audit_row(row,record,expected_pass,valid_rules,flags):
    rid=str(row.get("record_id") or "")
    missing=sorted(REQUIRED-set(row))
    if missing: flag(flags,rid,"MISSING_FIELDS",",".join(missing))
    if row.get("pass_id")!=expected_pass: flag(flags,rid,"INVALID_PASS_ID",str(row.get("pass_id")))
    if row.get("decision") not in DECISIONS: flag(flags,rid,"INVALID_DECISION",str(row.get("decision")))
    if row.get("confidence") not in CONFIDENCE: flag(flags,rid,"INVALID_CONFIDENCE",str(row.get("confidence")))
    if row.get("reference_answer_state") not in {"sealed","not_available"}: flag(flags,rid,"REFERENCE_ANSWER_EXPOSED",str(row.get("reference_answer_state")))
    if expected_pass=="A2" and row.get("a1_output_visible") is not False: flag(flags,rid,"A2_NOT_INFORMATION_ISOLATED")
    if not record: flag(flags,rid,"RECORD_NOT_IN_CORPUS"); return
    if row.get("input_record_sha256")!=canonical_hash(record): flag(flags,rid,"INPUT_HASH_INVALID","decision hash does not match frozen corpus row")
    primary=row.get("primary_rule_id")
    for rule in [primary]+list(row.get("secondary_rule_ids") or []):
        if rule is not None and rule not in valid_rules: flag(flags,rid,"UNKNOWN_RULE_ID",str(rule))
    anchors=row.get("evidence_anchors") or []
    if not anchors or not row.get("evidence_excerpt") or not row.get("rationale"): flag(flags,rid,"DECISION_NOT_AUDITABLE","all decisions require reason and exact source anchor")
    relations=[]
    for anchor in anchors:
        field=anchor.get("source_field"); quote=normalized(anchor.get("quote")); relations.append(anchor.get("relation"))
        if anchor.get("rule_id") is not None and anchor.get("rule_id") not in valid_rules: flag(flags,rid,"UNKNOWN_ANCHOR_RULE_ID",str(anchor.get("rule_id")))
        if not quote or quote not in normalized(source_text(record,field)): flag(flags,rid,"EVIDENCE_QUOTE_NOT_IN_RECORD",f"field={field}; quote={anchor.get('quote')}")
    decision=row.get("decision")
    if decision in {"retrieve","unresolved_retrieve"} and not ({"supports_eligibility","supports_uncertainty"}&set(relations)): flag(flags,rid,"RETRIEVAL_EVIDENCE_RELATION_INVALID",str(relations))
    if decision=="exclude" and "supports_exclusion" not in relations: flag(flags,rid,"DECISION_EVIDENCE_RELATION_INVALID",str(relations))
    if decision=="citation_context" and "supports_context" not in relations: flag(flags,rid,"DECISION_EVIDENCE_RELATION_INVALID",str(relations))
    if decision=="exclude":
        if not primary: flag(flags,rid,"EXCLUSION_WITHOUT_RULE")
        if row.get("confidence")=="low": flag(flags,rid,"LOW_CONFIDENCE_EXCLUSION","requires retrieval or adjudication")
    if expected_pass=="A2" and decision!="citation_context" and not row.get("challenge_basis"): flag(flags,rid,"A2_CHALLENGE_NOT_RECORDED")

def main():
    p=argparse.ArgumentParser(); p.add_argument("--pass-a1",required=True,type=Path); p.add_argument("--pass-a2",required=True,type=Path); p.add_argument("--rulebook",required=True,type=Path); p.add_argument("--corpus",required=True,type=Path); p.add_argument("--out-dir",required=True,type=Path); a=p.parse_args()
    flags=[]; rulebook=json.loads(a.rulebook.read_text(encoding="utf-8")); rule_hash=hashlib.sha256(a.rulebook.read_bytes()).hexdigest(); rules={str(x.get("rule_id")) for x in rulebook.get("rules",[]) if x.get("rule_id")}
    if rulebook.get("status")!="approved": flag(flags,"","RULEBOOK_NOT_APPROVED",str(rulebook.get("status")))
    corpus=read_jsonl(a.corpus,"CORPUS",flags); a1=read_jsonl(a.pass_a1,"A1",flags); a2=read_jsonl(a.pass_a2,"A2",flags)
    if set(a1)!=set(corpus) or set(a2)!=set(corpus): flag(flags,"","RECORD_SET_MISMATCH",f"corpus={len(corpus)} A1={len(a1)} A2={len(a2)}")
    for label,rows in (("A1",a1),("A2",a2)):
        for rid,row in rows.items():
            audit_row(row,corpus.get(rid),label,rules,flags)
            if row.get("rulebook_sha256")!=rule_hash: flag(flags,rid,"RULEBOOK_HASH_INVALID",label)
    common=sorted(set(a1)&set(a2)); agreement=Counter(); decision_counts={"A1":Counter(),"A2":Counter()}; confidence_counts={"A1":Counter(),"A2":Counter()}; rule_counts={"A1":Counter(),"A2":Counter()}
    for rid in common:
        if a1[rid].get("input_record_sha256")!=a2[rid].get("input_record_sha256"): flag(flags,rid,"INPUT_HASH_MISMATCH")
        agreement[(a1[rid].get("decision"),a2[rid].get("decision"))]+=1
        for label,rows in (("A1",a1),("A2",a2)):
            decision_counts[label][rows[rid].get("decision")]+=1; confidence_counts[label][rows[rid].get("confidence")]+=1; rule_counts[label][str(rows[rid].get("primary_rule_id"))]+=1
    a.out_dir.mkdir(parents=True,exist_ok=True)
    with (a.out_dir/"screening_transparency_flags.csv").open("w",encoding="utf-8",newline="") as h:
        w=csv.DictWriter(h,fieldnames=["record_id","severity","code","detail"]); w.writeheader(); w.writerows(flags)
    ar=[{"a1_decision":x[0],"a2_decision":x[1],"n":n} for x,n in sorted(agreement.items())]
    with (a.out_dir/"a1_a2_agreement.csv").open("w",encoding="utf-8",newline="") as h:
        w=csv.DictWriter(h,fieldnames=["a1_decision","a2_decision","n"]); w.writeheader(); w.writerows(ar)
    with (a.out_dir/"screening_audit_public.csv").open("w",encoding="utf-8",newline="") as h:
        fields=["record_id","a1_decision","a1_rule","a1_confidence","a2_decision","a2_rule","a2_confidence","agreement"]; w=csv.DictWriter(h,fieldnames=fields); w.writeheader()
        for rid in common: w.writerow({"record_id":rid,"a1_decision":a1[rid].get("decision"),"a1_rule":a1[rid].get("primary_rule_id"),"a1_confidence":a1[rid].get("confidence"),"a2_decision":a2[rid].get("decision"),"a2_rule":a2[rid].get("primary_rule_id"),"a2_confidence":a2[rid].get("confidence"),"agreement":a1[rid].get("decision")==a2[rid].get("decision")})
    metrics={"decision_counts":{k:dict(v) for k,v in decision_counts.items()},"confidence_counts":{k:dict(v) for k,v in confidence_counts.items()},"primary_rule_counts":{k:dict(v) for k,v in rule_counts.items()}}
    summary={"corpus_records":len(corpus),"records_a1":len(a1),"records_a2":len(a2),"records_common":len(common),"rulebook_sha256":rule_hash,"agreement":ar,"metrics":metrics,"blocking_flags":len(flags),"freeze_allowed":not flags}
    (a.out_dir/"screening_metrics.json").write_text(json.dumps(metrics,indent=2)+"\n",encoding="utf-8"); (a.out_dir/"screening_transparency_summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8"); print(json.dumps(summary,indent=2)); return 0 if not flags else 2

if __name__=="__main__": raise SystemExit(main())
