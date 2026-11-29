#!/usr/bin/env python3
"""Audit report identity, report-to-study linkage, and outcome source priority."""

import argparse, csv, json
from collections import defaultdict
from pathlib import Path


def rows(path):
    with path.open(encoding="utf-8") as h: return [json.loads(x) for x in h if x.strip()]


def main():
    p=argparse.ArgumentParser(); p.add_argument("--linkage",required=True,type=Path); p.add_argument("--fulltext-decisions",required=True,type=Path); p.add_argument("--out-dir",required=True,type=Path); a=p.parse_args()
    links=rows(a.linkage); decisions=rows(a.fulltext_decisions); flags=[]; by_report={}; identifiers={}; priority={}
    for row in links:
        rid=str(row.get("report_id") or "")
        if not rid: flags.append({"report_id":"","severity":"BLOCK","code":"MISSING_REPORT_ID","detail":""}); continue
        if rid in by_report: flags.append({"report_id":rid,"severity":"BLOCK","code":"DUPLICATE_LINKAGE_ROW","detail":""})
        by_report[rid]=row
        for kind,value in (row.get("identifiers") or {}).items():
            if not value: continue
            key=(kind,str(value).lower())
            previous=identifiers.get(key)
            if previous and previous!=(row.get("study_id")):
                flags.append({"report_id":rid,"severity":"BLOCK","code":"IDENTIFIER_LINKED_TO_MULTIPLE_STUDIES","detail":f"{kind}:{value}"})
            identifiers[key]=row.get("study_id")
        for source in row.get("outcome_source_priority") or []:
            if source.get("rank")==1:
                key=(row.get("study_id"),source.get("outcome_id"))
                if key in priority: flags.append({"report_id":rid,"severity":"BLOCK","code":"MULTIPLE_PRIMARY_REPORTS_FOR_OUTCOME","detail":str(key)})
                priority[key]=rid
        if row.get("cohort_overlap_group") and row.get("overlap_disposition")=="unresolved":
            flags.append({"report_id":rid,"severity":"BLOCK","code":"COHORT_OVERLAP_UNRESOLVED","detail":str(row.get("cohort_overlap_group"))})
    for decision in decisions:
        if decision.get("decision") not in {"include","link_only","citation_context"}: continue
        rid=str(decision.get("report_id") or ""); link=by_report.get(rid)
        if not link: flags.append({"report_id":rid,"severity":"BLOCK","code":"INCLUDED_REPORT_NOT_LINKED","detail":""}); continue
        if decision.get("decision")=="include":
            if link.get("link_status")!="locked" or not link.get("study_id"):
                flags.append({"report_id":rid,"severity":"BLOCK","code":"INCLUDED_REPORT_LINK_NOT_LOCKED","detail":str(link.get("link_status"))})
            if link.get("human_verification_status") not in {"human_verified","human_overridden"}:
                flags.append({"report_id":rid,"severity":"BLOCK","code":"LINKAGE_NOT_HUMAN_VERIFIED","detail":""})
            if decision.get("study_id")!=link.get("study_id"):
                flags.append({"report_id":rid,"severity":"BLOCK","code":"STUDY_ID_MISMATCH","detail":f"decision={decision.get('study_id')} linkage={link.get('study_id')}"})
    a.out_dir.mkdir(parents=True,exist_ok=True)
    with (a.out_dir/"report_study_linkage_flags.csv").open("w",encoding="utf-8",newline="") as h:
        w=csv.DictWriter(h,fieldnames=["report_id","severity","code","detail"]); w.writeheader(); w.writerows(flags)
    summary={"linkage_rows":len(links),"included_or_linked_reports":sum(x.get("decision") in {"include","link_only","citation_context"} for x in decisions),"studies":len({x.get("study_id") for x in links if x.get("study_id")}),"blocking_flags":len(flags),"linkage_audit_pass":not flags}
    (a.out_dir/"report_study_linkage_summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2)); return 0 if not flags else 2
if __name__=="__main__": raise SystemExit(main())
