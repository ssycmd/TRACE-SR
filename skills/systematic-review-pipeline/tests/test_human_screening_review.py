#!/usr/bin/env python3
"""Test exclusion/context sampling and mandatory risk-based human review."""

import json, subprocess, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SAMPLE=ROOT/'scripts'/'sample_consensus_exclusions.py'; SAMPLE_CONTEXT=ROOT/'scripts'/'sample_consensus_citation_context.py'; AUDIT=ROOT/'scripts'/'audit_human_screening_review.py'

def ai_row(record_id,pass_id,decision,risk=False):
    return {'record_id':record_id,'pass_id':pass_id,'decision':decision,'primary_rule_id':'REPORT-01','input_record_sha256':str({'REC-1':'1','REC-2':'2','REC-3':'3'}[record_id])*64,'article_type_evidence_strength':'abstract_only' if risk else 'structured','human_review_required':risk,'human_review_reasons':['abstract_only_article_type'] if risk else []}

def human_row(record_id,review_type,decision):
    rescue=decision in {'retrieve','unresolved_retrieve'}
    changed=(review_type=='consensus_citation_context_sample' and decision!='citation_context') or rescue
    return {'review_id':'H-'+record_id,'record_id':record_id,'review_type':review_type,'review_mode':'operational_unblinded','reviewer_id':'HUMAN-1','ai_outputs_visible':True,'blinded_to_ai_rationales':False,'preliminary_decision_recorded_before_unblinding':False,'human_decision':decision,'primary_rule_id':'REPORT-01','evidence_field':'abstract','evidence_excerpt':'Test evidence','evidence_anchors':[{'source_field':'abstract','quote':'Test evidence','char_start':0,'char_end':13}],'rationale':'Test rationale','review_date':'2026-01-01','rescue':rescue,'error_type':'article type' if changed else None,'implicated_rule_stratum':'REPORT-01' if changed else None,'remediation_status':'completed' if changed else 'not_applicable','notes':None}

def run_case(complete):
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        a1=[ai_row('REC-1','A1','exclude'),ai_row('REC-2','A1','retrieve'),ai_row('REC-3','A1','citation_context',True)]
        a2=[ai_row('REC-1','A2','exclude'),ai_row('REC-2','A2','exclude'),ai_row('REC-3','A2','citation_context',True)]
        for name,rows in [('a1.jsonl',a1),('a2.jsonl',a2)]: (t/name).write_text(''.join(json.dumps(x)+'\n' for x in rows))
        ex=t/'ex'; cx=t/'cx'
        assert subprocess.run(['python3',str(SAMPLE),'--pass-a1',str(t/'a1.jsonl'),'--pass-a2',str(t/'a2.jsonl'),'--out-dir',str(ex),'--seed','1'],capture_output=True).returncode==0
        assert subprocess.run(['python3',str(SAMPLE_CONTEXT),'--pass-a1',str(t/'a1.jsonl'),'--pass-a2',str(t/'a2.jsonl'),'--out-dir',str(cx),'--seed','2'],capture_output=True).returncode==0
        human=[human_row('REC-1','consensus_exclusion_sample','exclude'),human_row('REC-3','consensus_citation_context_sample','citation_context')]
        if complete:
            human += [human_row('REC-2','ai_disagreement','retrieve')]
        (t/'human.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in human))
        result=subprocess.run(['python3',str(AUDIT),'--pass-a1',str(t/'a1.jsonl'),'--pass-a2',str(t/'a2.jsonl'),'--human-reviews',str(t/'human.jsonl'),'--sample-manifest',str(ex/'consensus_exclusion_sample_manifest.json'),'--context-sample-manifest',str(cx/'consensus_citation_context_sample_manifest.json'),'--out-dir',str(t/'audit')],capture_output=True,text=True)
        return result.returncode,result.stdout+result.stderr

assert run_case(True)[0]==0
assert run_case(False)[0]==2
print('v1.4 human screening review tests: PASS')
