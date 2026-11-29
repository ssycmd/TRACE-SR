#!/usr/bin/env python3
"""Audit v1.4 model-derived dual-pass decisions and create review queues."""

import argparse, csv, hashlib, json
from collections import Counter
from pathlib import Path

REQUIRED={"schema_version","run_id","pass_id","record_id","input_record_sha256","decision","decision_basis","primary_rule_id","secondary_rule_ids","criterion_assessments","rationale","confidence","reviewer_type","reviewer_id","model_name","model_version","prompt_version","prompt_sha256","rulebook_version","rulebook_sha256","visible_fields","a1_output_visible","reference_answer_state","decision_timestamp","verification_status","article_type_evidence_strength","primary_trial_signals","human_review_required","human_review_reasons","review_priority","judgment_backend","decision_origin","inference_event_id","model_request_sha256","model_response_sha256"}
DECISIONS={"retrieve","exclude","citation_context","unresolved_retrieve"}; AMBIGUITIES={"mixed_population_extractability","intervention_or_exposure_timing","comparator_uncertainty","outcome_separability","design_conflict","companion_report_identity","bibliographic_identity_conflict","terminology_ambiguity","article_type_conflict","other_material_ambiguity"}

def canonical_hash(row): return hashlib.sha256(json.dumps(row,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def source_text(record,field):
    if field=="identifier":
        values=[]
        for key in ("doi","pmid","registry_id","identifier","identifiers"):
            value=record.get(key)
            if isinstance(value,dict): values.extend(str(x) for x in value.values())
            elif isinstance(value,list): values.extend(str(x) for x in value)
            elif value is not None: values.append(str(value))
        return " ".join(values)
    value=record.get(field)
    if isinstance(value,list): return " ".join(str(x) for x in value)
    return str(value or "")

def read_jsonl(path,label,flags):
    rows={}
    for number,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): continue
        try: row=json.loads(line)
        except json.JSONDecodeError as exc:
            flags.append({"record_id":"","severity":"BLOCK","code":"INVALID_JSON","detail":f"{label}:{number}:{exc}"}); continue
        rid=str(row.get("record_id") or "")
        if not rid or rid in rows: flags.append({"record_id":rid,"severity":"BLOCK","code":"MISSING_OR_DUPLICATE_RECORD_ID","detail":label})
        rows[rid]=row
    return rows

def flag(flags,rid,code,detail=""): flags.append({"record_id":rid,"severity":"BLOCK","code":code,"detail":detail})

def audit_row(row,record,pass_id,rules,flags):
    rid=str(row.get("record_id") or "")
    missing=sorted(REQUIRED-set(row))
    if missing: flag(flags,rid,"MISSING_FIELDS",",".join(missing))
    if row.get("schema_version")!="1.4": flag(flags,rid,"INVALID_SCHEMA_VERSION",str(row.get("schema_version")))
    if row.get("judgment_backend")!="llm" or row.get("decision_origin")!="model_output": flag(flags,rid,"NON_MODEL_SCREENING_DECISION")
    if row.get("pass_id")!=pass_id: flag(flags,rid,"INVALID_PASS_ID",str(row.get("pass_id")))
    if row.get("decision") not in DECISIONS: flag(flags,rid,"INVALID_DECISION",str(row.get("decision")))
    if pass_id=="A2" and row.get("a1_output_visible") is not False: flag(flags,rid,"A2_NOT_INFORMATION_ISOLATED")
    if row.get("reference_answer_state") not in {"sealed","not_available"}: flag(flags,rid,"REFERENCE_ANSWER_EXPOSED")
    if not record: flag(flags,rid,"RECORD_NOT_IN_CORPUS"); return
    if row.get("input_record_sha256")!=canonical_hash(record): flag(flags,rid,"INPUT_HASH_INVALID")
    used=[x for x in [row.get("primary_rule_id")]+list(row.get("secondary_rule_ids") or []) if x]
    assessments=row.get("criterion_assessments") or []; assessed=[]
    for assessment in assessments:
        rule_id=assessment.get("rule_id"); assessed.append(rule_id)
        if rule_id not in rules: flag(flags,rid,"UNKNOWN_ASSESSMENT_RULE",str(rule_id)); continue
        status=assessment.get("evidence_status"); anchors=assessment.get("evidence_anchors") or []; checked=set(assessment.get("fields_checked") or [])
        if not checked or not assessment.get("audit_rationale"): flag(flags,rid,"INCOMPLETE_CRITERION_ASSESSMENT",str(rule_id))
        if status=="reported" and not anchors: flag(flags,rid,"REPORTED_EVIDENCE_WITHOUT_ANCHOR",str(rule_id))
        if status=="not_reported" and anchors: flag(flags,rid,"NOT_REPORTED_HAS_ANCHOR",str(rule_id))
        for anchor in anchors:
            field=anchor.get("source_field"); text=source_text(record,field); quote=str(anchor.get("quote") or ""); start=anchor.get("char_start"); end=anchor.get("char_end")
            if field not in checked: flag(flags,rid,"ANCHOR_FIELD_NOT_LISTED_AS_CHECKED",f"{rule_id}:{field}")
            if not isinstance(start,int) or not isinstance(end,int) or start<0 or end<=start or end>len(text): flag(flags,rid,"INVALID_EVIDENCE_OFFSETS",f"{rule_id}:{field}:{start}:{end}")
            elif text[start:end]!=quote: flag(flags,rid,"EVIDENCE_OFFSET_OR_FIELD_MISMATCH",f"{rule_id}:{field}")
        judgment=assessment.get("judgment")
        relations={x.get("relation") for x in anchors}
        if judgment=="supports_exclusion" and status!="not_reported" and "supports_exclusion" not in relations: flag(flags,rid,"EXCLUSION_JUDGMENT_RELATION_MISMATCH",str(rule_id))
        if judgment=="supports_eligibility" and status!="not_reported" and "supports_eligibility" not in relations: flag(flags,rid,"ELIGIBILITY_JUDGMENT_RELATION_MISMATCH",str(rule_id))
    if len(assessed)!=len(set(assessed)): flag(flags,rid,"DUPLICATE_CRITERION_ASSESSMENT")
    for rule_id in used:
        if rule_id not in rules: flag(flags,rid,"UNKNOWN_RULE_ID",str(rule_id))
        if rule_id not in assessed: flag(flags,rid,"USED_RULE_LACKS_CRITERION_ASSESSMENT",str(rule_id))
    decision=row.get("decision"); primary=row.get("primary_rule_id")
    if decision=="exclude" and (not primary or not any(x.get("rule_id")==primary and x.get("judgment")=="supports_exclusion" for x in assessments)): flag(flags,rid,"EXCLUSION_NOT_SUPPORTED_BY_PRIMARY_RULE")
    if decision=="unresolved_retrieve":
        if row.get("ambiguity_type") not in AMBIGUITIES: flag(flags,rid,"INVALID_OR_MISSING_AMBIGUITY_TYPE")
        if not row.get("ambiguity_description") or len(row.get("competing_interpretations") or [])<2 or not row.get("decision_consequence") or not row.get("resolution_target"): flag(flags,rid,"UNRESOLVED_FIELDS_INCOMPLETE")
    strength=row.get("article_type_evidence_strength")
    signals=row.get("primary_trial_signals") or []
    reasons=set(row.get("human_review_reasons") or [])
    primary_domain=rules.get(primary,{}).get("domain") if primary else None
    type_routing=decision in {"exclude","citation_context"} and primary_domain in {"design","report_type"}
    risk_reasons=set()
    routing_anchors=[]
    if primary:
        for assessment in assessments:
            if assessment.get("rule_id")==primary:
                routing_anchors.extend(assessment.get("evidence_anchors") or [])
    if type_routing and strength in {"abstract_only","conflicting"}:
        risk_reasons.add("abstract_only_article_type" if strength=="abstract_only" else "article_type_conflict")
    if type_routing and strength not in {"structured","title_explicit","abstract_only","conflicting"}:
        flag(flags,rid,"ARTICLE_TYPE_EVIDENCE_STRENGTH_MISSING",str(strength))
    if type_routing and strength=="structured" and not any(x.get("source_field") in {"publication_type","identifier","registry_link"} for x in routing_anchors):
        flag(flags,rid,"STRUCTURED_ARTICLE_TYPE_WITHOUT_STRUCTURED_ANCHOR")
    if type_routing and strength=="title_explicit" and not any(x.get("source_field")=="title" for x in routing_anchors):
        flag(flags,rid,"TITLE_EXPLICIT_ARTICLE_TYPE_WITHOUT_TITLE_ANCHOR")
    if type_routing and strength=="abstract_only" and not any(x.get("source_field")=="abstract" for x in routing_anchors):
        flag(flags,rid,"ABSTRACT_ONLY_ARTICLE_TYPE_WITHOUT_ABSTRACT_ANCHOR")
    signal_set=set(signals)
    if type_routing and signal_set:
        risk_reasons.add("primary_trial_signal_conflict")
    if risk_reasons and row.get("human_review_required") is not True:
        flag(flags,rid,"RISKY_ARTICLE_TYPE_NOT_QUEUED",",".join(sorted(risk_reasons)))
    if not risk_reasons.issubset(reasons):
        flag(flags,rid,"HUMAN_REVIEW_REASON_INCOMPLETE",",".join(sorted(risk_reasons-reasons)))
    if row.get("human_review_required") is True and not reasons:
        flag(flags,rid,"HUMAN_REVIEW_REQUIRED_WITHOUT_REASON")
    expected_priority="P1" if {"article_type_conflict","primary_trial_signal_conflict"}&reasons else "P2" if row.get("human_review_required") is True else "none"
    if row.get("review_priority")!=expected_priority:
        flag(flags,rid,"INVALID_REVIEW_PRIORITY",f"expected={expected_priority};actual={row.get('review_priority')}")
    if pass_id=="A2":
        if decision!="citation_context" and not row.get("challenge_basis"): flag(flags,rid,"A2_CHALLENGE_NOT_RECORDED")
        for assessment in assessments:
            rule=rules.get(assessment.get("rule_id"),{})
            hard=rule.get("hard_exclusion") is True and rule.get("a2_rescue_allowed") is False
            explicit=assessment.get("judgment")=="supports_exclusion" and assessment.get("evidence_status")=="reported"
            conflict=decision=="unresolved_retrieve" and row.get("ambiguity_type")=="article_type_conflict" and assessment.get("evidence_status")=="conflicting"
            if hard and explicit and decision!="exclude" and not conflict: flag(flags,rid,"A2_RESCUED_EXPLICIT_HARD_EXCLUSION",str(assessment.get("rule_id")))

def main():
    p=argparse.ArgumentParser(); p.add_argument("--pass-a1",required=True,type=Path); p.add_argument("--pass-a2",required=True,type=Path); p.add_argument("--rulebook",required=True,type=Path); p.add_argument("--corpus",required=True,type=Path); p.add_argument("--review-mode",choices=["operational_unblinded","benchmark_blinded"],default="operational_unblinded"); p.add_argument("--out-dir",required=True,type=Path); a=p.parse_args()
    flags=[]; rulebook=json.loads(a.rulebook.read_text(encoding="utf-8")); rule_hash=hashlib.sha256(a.rulebook.read_bytes()).hexdigest(); rules={str(x.get("rule_id")):x for x in rulebook.get("rules",[]) if x.get("rule_id")}
    if rulebook.get("status")!="approved": flag(flags,"","RULEBOOK_NOT_APPROVED")
    corpus=read_jsonl(a.corpus,"CORPUS",flags); a1=read_jsonl(a.pass_a1,"A1",flags); a2=read_jsonl(a.pass_a2,"A2",flags)
    if set(a1)!=set(corpus) or set(a2)!=set(corpus): flag(flags,"","RECORD_SET_MISMATCH",f"corpus={len(corpus)} A1={len(a1)} A2={len(a2)}")
    for label,rows in (("A1",a1),("A2",a2)):
        for rid,row in rows.items():
            audit_row(row,corpus.get(rid),label,rules,flags)
            if row.get("rulebook_sha256")!=rule_hash: flag(flags,rid,"RULEBOOK_HASH_INVALID",label)
    common=sorted(set(a1)&set(a2)); agreement=Counter()
    for rid in common:
        if a1[rid].get("input_record_sha256")!=a2[rid].get("input_record_sha256"): flag(flags,rid,"INPUT_HASH_MISMATCH")
        agreement[(a1[rid].get("decision"),a2[rid].get("decision"))]+=1
    a.out_dir.mkdir(parents=True,exist_ok=True)
    with (a.out_dir/"screening_transparency_flags.csv").open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=["record_id","severity","code","detail"]); writer.writeheader(); writer.writerows(flags)
    public_fields=["record_id","a1_decision","a1_rule","a1_confidence","a2_decision","a2_rule","a2_confidence","agreement","human_review_required","human_review_reasons","review_priority"]
    with (a.out_dir/"screening_audit_public.csv").open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=public_fields); writer.writeheader()
        for rid in common:
            required=a1[rid].get("decision")!=a2[rid].get("decision") or "unresolved_retrieve" in {a1[rid].get("decision"),a2[rid].get("decision")} or a1[rid].get("human_review_required") is True or a2[rid].get("human_review_required") is True
            reasons=sorted(set(a1[rid].get("human_review_reasons") or [])|set(a2[rid].get("human_review_reasons") or []))
            queue_reasons=set(reasons)
            if a1[rid].get("decision")!=a2[rid].get("decision"): queue_reasons.add("ai_disagreement")
            if "unresolved_retrieve" in {a1[rid].get("decision"),a2[rid].get("decision")}: queue_reasons.add("ai_unresolved")
            if "conflicting" in {a1[rid].get("article_type_evidence_strength"),a2[rid].get("article_type_evidence_strength")}: queue_reasons.add("article_type_conflict")
            priority="P1" if {"article_type_conflict","primary_trial_signal_conflict","ai_unresolved"}&queue_reasons else "P2" if required else "none"
            writer.writerow({"record_id":rid,"a1_decision":a1[rid].get("decision"),"a1_rule":a1[rid].get("primary_rule_id"),"a1_confidence":a1[rid].get("confidence"),"a2_decision":a2[rid].get("decision"),"a2_rule":a2[rid].get("primary_rule_id"),"a2_confidence":a2[rid].get("confidence"),"agreement":a1[rid].get("decision")==a2[rid].get("decision"),"human_review_required":required,"human_review_reasons":"|".join(sorted(queue_reasons)),"review_priority":priority})
    queue=a.out_dir/("operational_unblinded_review_queue.jsonl" if a.review_mode=="operational_unblinded" else "benchmark_blinded_review_queue.jsonl")
    rows=[]
    for rid in common:
        needs=a1[rid].get("decision")!=a2[rid].get("decision") or "unresolved_retrieve" in {a1[rid].get("decision"),a2[rid].get("decision")} or a1[rid].get("human_review_required") is True or a2[rid].get("human_review_required") is True
        if not needs: continue
        queue_reasons=set(a1[rid].get("human_review_reasons") or [])|set(a2[rid].get("human_review_reasons") or [])
        if a1[rid].get("decision")!=a2[rid].get("decision"): queue_reasons.add("ai_disagreement")
        if "unresolved_retrieve" in {a1[rid].get("decision"),a2[rid].get("decision")}: queue_reasons.add("ai_unresolved")
        if "conflicting" in {a1[rid].get("article_type_evidence_strength"),a2[rid].get("article_type_evidence_strength")}: queue_reasons.add("article_type_conflict")
        priority="P1" if {"article_type_conflict","primary_trial_signal_conflict","ai_unresolved"}&queue_reasons else "P2"
        row={"record_id":rid,"review_priority":priority,"title":corpus[rid].get("title"),"abstract":corpus[rid].get("abstract"),"human_review_reasons":sorted(queue_reasons),"human_final_decision":None,"human_rule_id":None,"human_rationale":None}
        if a.review_mode=="operational_unblinded": row.update({"A1":a1[rid],"A2":a2[rid]})
        rows.append(row)
    rows.sort(key=lambda x:({"P1":0,"P2":1,"P3":2}.get(x["review_priority"],3),x["record_id"]))
    queue.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows),encoding="utf-8")
    ar=[{"a1_decision":key[0],"a2_decision":key[1],"n":value} for key,value in sorted(agreement.items())]
    summary={"schema_version":"1.4","review_mode":a.review_mode,"corpus_records":len(corpus),"records_a1":len(a1),"records_a2":len(a2),"agreement":ar,"human_review_queue_records":len(rows),"queue_path":str(queue),"blocking_flags":len(flags),"freeze_allowed":not flags}
    (a.out_dir/"screening_transparency_summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8"); print(json.dumps(summary,indent=2)); return 0 if not flags else 2

if __name__=="__main__": raise SystemExit(main())
