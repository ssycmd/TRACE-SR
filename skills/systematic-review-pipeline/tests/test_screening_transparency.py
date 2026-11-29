#!/usr/bin/env python3
"""Test v1.4 evidence provenance, article-type safeguards, and A2 hard exclusions."""

import hashlib, json, subprocess, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]; AUDIT=ROOT/'scripts'/'audit_screening_transparency.py'
def record_hash(row): return hashlib.sha256(json.dumps(row,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def row(pass_id,decision,record,rule_hash,hard=False,ambiguity=False,strength='not_applicable',signals=None,review=False,reasons=None,anchor_field=None):
    field=anchor_field or ('title' if hard and strength=='title_explicit' else 'abstract' if hard and strength=='abstract_only' else 'publication_type' if hard else 'abstract'); quote=record[field]; relation='supports_exclusion' if hard else 'supports_eligibility'; judgment='supports_exclusion' if hard else 'supports_eligibility'
    result={'schema_version':'1.4','run_id':'RUN','pass_id':pass_id,'record_id':'R1','input_record_sha256':record_hash(record),'decision':decision,'decision_basis':'explicit_exclusion' if hard else 'positive_eligibility','primary_rule_id':'TYPE-01' if hard else 'POP-01','secondary_rule_ids':[],'criterion_assessments':[{'rule_id':'TYPE-01' if hard else 'POP-01','judgment':judgment,'evidence_status':'reported','evidence_anchors':[{'source_field':field,'quote':quote,'char_start':0,'char_end':len(quote),'relation':relation}],'fields_checked':[field],'audit_rationale':'Exact visible evidence.'}],'rationale':'Concise auditable rationale.','challenge_basis':['hard_exclusion_checked'] if pass_id=='A2' else None,'ambiguity_type':None,'ambiguity_description':None,'competing_interpretations':None,'decision_consequence':None,'resolution_target':None,'article_type_evidence_strength':strength,'primary_trial_signals':signals or [],'human_review_required':review,'human_review_reasons':reasons or [],'review_priority':'P1' if {'article_type_conflict','primary_trial_signal_conflict'} & set(reasons or []) else 'P2' if review else 'none','confidence':'high','reviewer_type':'ai','reviewer_id':pass_id,'model_name':'model','model_version':'v','runtime_id':'rt','prompt_version':'v1.4','prompt_sha256':'2'*64,'rulebook_version':'1.0','rulebook_sha256':rule_hash,'visible_fields':['title','abstract','publication_type'],'a1_output_visible':pass_id=='A1','reference_answer_state':'sealed','decision_timestamp':'2026-01-01','verification_status':'unverified','judgment_backend':'llm','decision_origin':'model_output','inference_event_id':f'RUN-{pass_id}-R1','model_request_sha256':'3'*64,'model_response_sha256':'4'*64}
    if ambiguity:
        result.update({'decision':'unresolved_retrieve','ambiguity_type':'article_type_conflict','ambiguity_description':'Metadata and abstract conflict.','competing_interpretations':['editorial','original study'],'decision_consequence':'Changes eligibility.','resolution_target':'Verify full record type.','article_type_evidence_strength':'conflicting','human_review_required':True,'human_review_reasons':['article_type_conflict'],'review_priority':'P1'}); result['criterion_assessments'][0]['evidence_status']='conflicting'
    return result

def run_case(a2_decision='exclude',a2_ambiguity=False,strength='structured',signals=None,review=False,reasons=None,anchor_field=None):
    with tempfile.TemporaryDirectory() as td:
        t=Path(td); record={'record_id':'R1','title':'Test','abstract':'Adults with target disease were enrolled.','publication_type':'Editorial'}; corpus=t/'corpus.jsonl'; corpus.write_text(json.dumps(record)+'\n')
        rulebook={'topic_id':'T','gate1_version':'1.0','status':'approved','rules':[{'rule_id':'POP-01','domain':'population'},{'rule_id':'TYPE-01','domain':'report_type','hard_exclusion':True,'a2_rescue_allowed':False}],'ambiguity_policy':{},'secondary_evidence_policy':{}}; rule=t/'rule.json'; rule.write_text(json.dumps(rulebook)); rule_hash=hashlib.sha256(rule.read_bytes()).hexdigest()
        a1=t/'a1.jsonl'; a2=t/'a2.jsonl'; a1.write_text(json.dumps(row('A1','exclude',record,rule_hash,hard=True,strength=strength,signals=signals,review=review,reasons=reasons,anchor_field=anchor_field))+'\n'); a2.write_text(json.dumps(row('A2',a2_decision,record,rule_hash,hard=True,ambiguity=a2_ambiguity,strength=strength,signals=signals,review=review,reasons=reasons,anchor_field=anchor_field))+'\n')
        out=t/'out'; result=subprocess.run(['python3',str(AUDIT),'--pass-a1',str(a1),'--pass-a2',str(a2),'--rulebook',str(rule),'--corpus',str(corpus),'--review-mode','operational_unblinded','--out-dir',str(out)],capture_output=True,text=True)
        queue=out/'operational_unblinded_review_queue.jsonl'
        return result.returncode, queue.read_text() if queue.exists() else '', result.stdout+result.stderr

assert run_case('exclude')[0]==0
assert run_case('retrieve')[0]==2, 'A2 must not rescue explicit hard exclusion without conflict'
code,queue,_=run_case('unresolved_retrieve',True); assert code==0 and '"A1"' in queue and '"A2"' in queue
code,queue,_=run_case('exclude',strength='abstract_only',review=True,reasons=['abstract_only_article_type']); assert code==0 and 'R1' in queue
assert run_case('exclude',strength='abstract_only',review=False)[0]==2, 'abstract-only article type must be queued'
code,queue,_=run_case('exclude',signals=['eligible_intervention','eligible_population','randomized_design','numeric_results'],review=True,reasons=['primary_trial_signal_conflict']); assert code==0 and 'R1' in queue
assert run_case('exclude',signals=['eligible_intervention','eligible_population','randomized_design','numeric_results'],review=False)[0]==2, 'primary-trial conflict must be queued'
code,queue,_=run_case('exclude',signals=['randomized_design'],review=True,reasons=['primary_trial_signal_conflict']); assert code==0 and 'R1' in queue
assert run_case('exclude',signals=['randomized_design'],review=False)[0]==2, 'any material primary-trial signal must be queued'
assert run_case('exclude',strength='title_explicit',anchor_field='publication_type')[0]==2, 'title-explicit routing requires an exact title anchor'
print('v1.4 screening transparency tests: PASS')
