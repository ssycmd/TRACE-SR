#!/usr/bin/env python3
import hashlib, json, subprocess, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'scripts'/'build_model_screening_requests.py'
AUDIT=ROOT/'scripts'/'audit_model_screening_provenance.py'
def h(x): return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

with tempfile.TemporaryDirectory() as td:
    t=Path(td)
    record={'record_id':'R1','title':'Eligible randomized trial','abstract':'Adults were randomized.','publication_type':'Randomized Controlled Trial','identifier':'PMID:1'}
    corpus=t/'corpus.jsonl'; corpus.write_text(json.dumps(record)+'\n')
    rule=t/'rule.json'; rule.write_text(json.dumps({'topic_id':'T','gate1_version':'1','status':'approved','rules':[{'rule_id':'POP-01'}]}))
    prompt=t/'prompt.txt'; prompt.write_text('Apply A1 semantically.')
    requests=t/'requests.jsonl'
    subprocess.run(['python3',str(BUILD),'--corpus',str(corpus),'--rulebook',str(rule),'--prompt',str(prompt),'--pass-id','A1','--run-id','RUN','--reference-answer-state','sealed','--out',str(requests)],check=True,capture_output=True)
    request=json.loads(requests.read_text())
    raw={'decision':'retrieve','decision_basis':'positive_eligibility','primary_rule_id':'POP-01','secondary_rule_ids':[],'criterion_assessments':[{'rule_id':'POP-01','judgment':'supports_eligibility','evidence_status':'reported','evidence_anchors':[{'source_field':'abstract','quote':'Adults were randomized.','relation':'supports_eligibility'}],'fields_checked':['abstract'],'audit_rationale':'The record reports eligible adults.'}],'rationale':'Eligible population and randomized design.','confidence':'high','article_type_evidence_strength':'structured','primary_trial_signals':['eligible_population','randomized_design'],'human_review_required':False,'human_review_reasons':[],'review_priority':'none'}
    response_hash=h(raw); event_id='RUN-A1-R1'
    raw_path=t/'raw.jsonl'; raw_path.write_text(json.dumps({'inference_event_id':event_id,'pass_id':'A1','record_id':'R1','raw_response':raw})+'\n')
    event={'schema_version':'1.0','inference_event_id':event_id,'judgment_backend':'llm','decision_origin':'model_output','pass_id':'A1','record_id':'R1','input_record_sha256':h(record),'provider':'test-provider','provider_response_id':'resp-1','model_name':'test-model','model_version':'1','parameters':{'temperature':0},'prompt_sha256':request['prompt_sha256'],'rulebook_sha256':request['rulebook_sha256'],'model_request_sha256':request['model_request_sha256'],'model_response_sha256':response_hash,'started_at_utc':'2026-01-01T00:00:00Z','completed_at_utc':'2026-01-01T00:00:01Z','records_in_inference':1,'reference_answer_state':'sealed','other_pass_output_visible':False}
    events=t/'events.jsonl'; events.write_text(json.dumps(event)+'\n')
    decision={**raw,'record_id':'R1','judgment_backend':'llm','decision_origin':'model_output','inference_event_id':event_id,'model_request_sha256':request['model_request_sha256'],'model_response_sha256':response_hash}
    decisions=t/'decisions.jsonl'; decisions.write_text(json.dumps(decision)+'\n')
    out=t/'out'
    cmd=['python3',str(AUDIT),'--pass-id','A1','--corpus',str(corpus),'--requests',str(requests),'--decisions',str(decisions),'--events',str(events),'--raw-responses',str(raw_path),'--out-dir',str(out)]
    assert subprocess.run(cmd,capture_output=True).returncode==0
    bad=dict(event); bad['judgment_backend']='deterministic_adapter'; events.write_text(json.dumps(bad)+'\n')
    assert subprocess.run(cmd,capture_output=True).returncode==2

print('Model screening provenance tests: PASS')
