#!/usr/bin/env python3
"""Audit executed searches against a frozen plan and immutable raw exports."""

import argparse, csv, hashlib, json
from pathlib import Path


def sha_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(); p.add_argument("--frozen-plan",required=True,type=Path); p.add_argument("--runs",required=True,type=Path); p.add_argument("--out-dir",required=True,type=Path); a=p.parse_args()
    plan=json.loads(a.frozen_plan.read_text(encoding="utf-8")); plan_hash=sha_file(a.frozen_plan)
    expected={x["source_id"]:x for x in plan.get("translations",[])}; seen={}; flags=[]
    with a.runs.open(encoding="utf-8") as h:
        for n,line in enumerate(h,1):
            if not line.strip(): continue
            try: r=json.loads(line)
            except json.JSONDecodeError as exc:
                flags.append({"source_id":"","severity":"BLOCK","code":"INVALID_JSON","detail":f"line {n}: {exc}"}); continue
            sid=str(r.get("source_id") or "")
            if sid in seen: flags.append({"source_id":sid,"severity":"BLOCK","code":"DUPLICATE_SEARCH_RUN","detail":""})
            seen[sid]=r; e=expected.get(sid)
            if not e: flags.append({"source_id":sid,"severity":"BLOCK","code":"UNPLANNED_SOURCE","detail":""}); continue
            checks=(("search_plan_sha256",plan_hash),("search_plan_version",plan.get("version")),("database",e.get("database")),("platform",e.get("platform")),("interface",e.get("interface")),("adapter_version",e.get("adapter_version")),("exact_query_sha256",e.get("query_sha256")))
            for field,want in checks:
                if r.get(field)!=want: flags.append({"source_id":sid,"severity":"BLOCK","code":"SEARCH_CONTRACT_MISMATCH","detail":f"{field}: {r.get(field)!r} != {want!r}"})
            if hashlib.sha256(str(r.get("executed_query") or "").encode()).hexdigest()!=e.get("query_sha256"):
                flags.append({"source_id":sid,"severity":"BLOCK","code":"EXECUTED_QUERY_CHANGED","detail":""})
            export=Path(str(r.get("raw_export_path") or ""))
            if not export.is_file() or not r.get("raw_export_sha256"):
                flags.append({"source_id":sid,"severity":"BLOCK","code":"RAW_EXPORT_MISSING","detail":str(export)})
            elif sha_file(export)!=r.get("raw_export_sha256"):
                flags.append({"source_id":sid,"severity":"BLOCK","code":"RAW_EXPORT_HASH_INVALID","detail":str(export)})
            deviations=r.get("deviations") or []; approval=r.get("deviation_approval") or {}
            if deviations and not approval.get("approved"):
                flags.append({"source_id":sid,"severity":"BLOCK","code":"UNAPPROVED_SEARCH_DEVIATION","detail":"; ".join(deviations)})
    for sid in expected:
        if sid not in seen: flags.append({"source_id":sid,"severity":"BLOCK","code":"PLANNED_SEARCH_NOT_RUN","detail":""})
    a.out_dir.mkdir(parents=True,exist_ok=True)
    with (a.out_dir/"search_run_flags.csv").open("w",encoding="utf-8",newline="") as h:
        w=csv.DictWriter(h,fieldnames=["source_id","severity","code","detail"]); w.writeheader(); w.writerows(flags)
    summary={"planned_sources":len(expected),"executed_sources":len(seen),"blocking_flags":len(flags),"gate2_search_audit_pass":not flags}
    (a.out_dir/"search_run_summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8"); print(json.dumps(summary,indent=2)); return 0 if not flags else 2


if __name__=="__main__": raise SystemExit(main())
