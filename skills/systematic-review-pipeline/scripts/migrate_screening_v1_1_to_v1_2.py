#!/usr/bin/env python3
"""Migrate auditable v1.1 screening rows to v1.2; never invent missing evidence."""

import argparse, json
from pathlib import Path

def source_text(record,field):
    if field=="identifier": return " ".join(str(record.get(x) or "") for x in ("doi","pmid","registry_id","identifier"))
    value=record.get(field); return " ".join(str(x) for x in value) if isinstance(value,list) else str(value or "")

def load(path): return {x["record_id"]:x for x in (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip())}

def main():
    p=argparse.ArgumentParser(); p.add_argument("--legacy-decisions",required=True,type=Path); p.add_argument("--corpus",required=True,type=Path); p.add_argument("--out",required=True,type=Path); p.add_argument("--flags",required=True,type=Path); a=p.parse_args()
    corpus=load(a.corpus); out=[]; flags=[]
    for number,line in enumerate(a.legacy_decisions.read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): continue
        old=json.loads(line); rid=old.get("record_id"); record=corpus.get(rid)
        if not record: flags.append({"record_id":rid,"code":"RECORD_NOT_IN_CORPUS"}); continue
        grouped={}
        for anchor in old.get("evidence_anchors") or []:
            rule_id=anchor.get("rule_id") or old.get("primary_rule_id")
            field=anchor.get("source_field"); quote=str(anchor.get("quote") or ""); text=source_text(record,field); start=text.find(quote)
            if not rule_id or start<0:
                flags.append({"record_id":rid,"code":"LEGACY_EVIDENCE_REQUIRES_HUMAN_REVIEW","detail":f"rule={rule_id} field={field}"}); continue
            grouped.setdefault(rule_id,[]).append({"source_field":field,"quote":quote,"char_start":start,"char_end":start+len(quote),"relation":anchor.get("relation")})
        used=[x for x in [old.get("primary_rule_id")]+list(old.get("secondary_rule_ids") or []) if x]
        assessments=[]
        for rule_id in dict.fromkeys(used):
            anchors=grouped.get(rule_id,[])
            if not anchors:
                flags.append({"record_id":rid,"code":"USED_RULE_WITHOUT_MIGRATABLE_EVIDENCE","detail":rule_id}); continue
            relations={x.get("relation") for x in anchors}; judgment="supports_exclusion" if "supports_exclusion" in relations else "supports_eligibility" if "supports_eligibility" in relations else "unclear"
            assessments.append({"rule_id":rule_id,"judgment":judgment,"evidence_status":"reported","evidence_anchors":anchors,"fields_checked":sorted({x["source_field"] for x in anchors}),"audit_rationale":f"Migrated from v1.1 evidence anchors; human re-verification required for {rule_id}."})
        row={key:value for key,value in old.items() if key not in {"evidence_field","evidence_excerpt","evidence_anchors"}}
        row["schema_version"]="1.2"; row["criterion_assessments"]=assessments; row["verification_status"]="unverified"
        if row.get("decision")=="unresolved_retrieve":
            for key in ("ambiguity_type","ambiguity_description","competing_interpretations","decision_consequence","resolution_target"):
                if not row.get(key): flags.append({"record_id":rid,"code":"UNRESOLVED_FIELD_REQUIRES_HUMAN_COMPLETION","detail":key})
        out.append(row)
    a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in out),encoding="utf-8")
    a.flags.parent.mkdir(parents=True,exist_ok=True); a.flags.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in flags),encoding="utf-8")
    print(json.dumps({"migrated_rows":len(out),"blocking_review_flags":len(flags),"freeze_allowed":not flags},indent=2)); return 0 if not flags else 2

if __name__=="__main__": raise SystemExit(main())
