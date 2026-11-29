#!/usr/bin/env python3
"""Audit outcome extraction cells before an analysis-ready freeze."""

import argparse, csv, json, math, re
from collections import defaultdict
from pathlib import Path


def main():
    p=argparse.ArgumentParser(); p.add_argument("--extraction",required=True,type=Path); p.add_argument("--out-dir",required=True,type=Path)
    p.add_argument("--require-freeze",action="store_true",help="fail unless every row in this explicit analysis subset is ready")
    a=p.parse_args()
    rows=[]; flags=[]; seen=set(); analytic_keys=defaultdict(list)
    with a.extraction.open(encoding="utf-8") as h:
        for n,line in enumerate(h,1):
            if not line.strip(): continue
            try: row=json.loads(line)
            except json.JSONDecodeError as exc:
                flags.append({"extraction_id":"","severity":"BLOCK","code":"INVALID_JSON","detail":f"line {n}: {exc}"}); continue
            if not isinstance(row,dict):
                flags.append({"extraction_id":"","severity":"BLOCK","code":"INVALID_ROW_TYPE","detail":str(n)}); continue
            rows.append(row); eid=str(row.get("extraction_id") or "")
            if type(row.get("analysis_ready")) is not bool:
                flags.append({"extraction_id":eid,"severity":"BLOCK","code":"INVALID_READY_FLAG","detail":"must be JSON boolean"})
            if not eid: flags.append({"extraction_id":"","severity":"BLOCK","code":"MISSING_EXTRACTION_ID","detail":str(n)})
            elif eid in seen: flags.append({"extraction_id":eid,"severity":"BLOCK","code":"DUPLICATE_EXTRACTION_ID","detail":""})
            seen.add(eid)
            anchor=row.get("source_anchor") or {}
            if not isinstance(anchor,dict):
                flags.append({"extraction_id":eid,"severity":"BLOCK","code":"INVALID_ANCHOR","detail":""}); anchor={}
            if not row.get("source_document_sha256") or not anchor.get("location_label") or not anchor.get("excerpt"):
                flags.append({"extraction_id":eid,"severity":"BLOCK","code":"SOURCE_PROVENANCE_INCOMPLETE","detail":""})
            if row.get("analysis_ready") and row.get("verification_status") not in {"human_verified","human_corrected"}:
                flags.append({"extraction_id":eid,"severity":"BLOCK","code":"ANALYSIS_READY_NOT_HUMAN_VERIFIED","detail":""})
            if row.get("analysis_ready") and anchor.get("quote_verification") not in {"human_verified","human_corrected"}:
                flags.append({"extraction_id":eid,"severity":"BLOCK","code":"ANALYSIS_READY_QUOTE_NOT_HUMAN_VERIFIED","detail":""})
            if row.get("analysis_ready") is True:
                for field in ("study_id","report_id","outcome_id","outcome_definition","time_origin","time_window","estimand","data_type","analysis_population"):
                    if not isinstance(row.get(field),str) or not row[field].strip():
                        flags.append({"extraction_id":eid,"severity":"BLOCK","code":"READY_METADATA_MISSING","detail":field})
                if not re.fullmatch(r"[a-fA-F0-9]{64}",str(row.get("source_document_sha256",""))):
                    flags.append({"extraction_id":eid,"severity":"BLOCK","code":"INVALID_SOURCE_HASH","detail":""})
                if row.get("data_type") not in {"binary","continuous","time_to_event","count_rate"}:
                    flags.append({"extraction_id":eid,"severity":"BLOCK","code":"NONQUANTITATIVE_READY_CELL","detail":""})
                elif row.get("data_type")!="binary" and (not row.get("effect_measure") or any(row.get(k) is None for k in ("effect_estimate","ci_lower","ci_upper"))):
                    flags.append({"extraction_id":eid,"severity":"BLOCK","code":"QUANTITATIVE_EFFECT_NOT_REPORTED","detail":"verified effect and CI required by inherited schema"})
            if row.get("value_origin") in {"calculated","digitized"} and (not row.get("calculation_formula") or not row.get("calculation_inputs")):
                flags.append({"extraction_id":eid,"severity":"BLOCK","code":"DERIVED_VALUE_NOT_REPRODUCIBLE","detail":""})
            if row.get("data_type")=="binary":
                vals=[row.get(k) for k in ("treatment_events","treatment_total","control_events","control_total")]
                if any(type(v) is not int for v in vals): flags.append({"extraction_id":eid,"severity":"BLOCK","code":"BINARY_COUNTS_INCOMPLETE_OR_NONINTEGER","detail":str(vals)})
                elif min(vals)<0 or vals[0]>vals[1] or vals[2]>vals[3] or vals[1]<=0 or vals[3]<=0:
                    flags.append({"extraction_id":eid,"severity":"BLOCK","code":"BINARY_COUNTS_INVALID","detail":str(vals)})
            estimate=row.get("effect_estimate"); lo=row.get("ci_lower"); hi=row.get("ci_upper")
            if any(x is not None for x in (estimate,lo,hi)) and (not all(type(x) in (int,float) and math.isfinite(x) for x in (estimate,lo,hi)) or not lo<=estimate<=hi):
                flags.append({"extraction_id":eid,"severity":"BLOCK","code":"EFFECT_CI_INVALID","detail":f"{lo},{estimate},{hi}"})
            if row.get("analysis_ready"):
                key=(row.get("study_id"),row.get("outcome_id"),row.get("time_window"),row.get("estimand")); analytic_keys[key].append(row)
    for key,group in analytic_keys.items():
        if len(group)>1 and any(not x.get("dependence_group") or not x.get("dependence_handling") for x in group):
            for row in group: flags.append({"extraction_id":row.get("extraction_id",""),"severity":"BLOCK","code":"DEPENDENT_EFFECTS_NOT_HANDLED","detail":str(key)})
    a.out_dir.mkdir(parents=True,exist_ok=True)
    with (a.out_dir/"extraction_audit_flags.csv").open("w",encoding="utf-8",newline="") as h:
        w=csv.DictWriter(h,fieldnames=["extraction_id","severity","code","detail"]); w.writeheader(); w.writerows(flags)
    ready=sum(x.get("analysis_ready") is True for x in rows)
    freeze_reasons=[]
    if not rows: freeze_reasons.append("EMPTY_EXTRACTION_SET")
    if ready==0: freeze_reasons.append("NO_ANALYSIS_READY_CELLS")
    if ready<len(rows): freeze_reasons.append("UNREADY_CELLS_IN_FREEZE_SET")
    if flags: freeze_reasons.append("STRUCTURAL_OR_VERIFICATION_ERRORS")
    summary={"extraction_cells":len(rows),"analysis_ready_cells":ready,"blocking_flags":len(flags),
        "data_integrity_pass":not flags,"analysis_ready_freeze_allowed":not freeze_reasons,
        "freeze_blocking_reasons":freeze_reasons,"requires_PI_Gate5_approval":True}
    (a.out_dir/"extraction_audit_summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2)); return 0 if not flags and (not a.require_freeze or not freeze_reasons) else 2
if __name__=="__main__": raise SystemExit(main())
