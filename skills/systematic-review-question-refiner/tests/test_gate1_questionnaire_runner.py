#!/usr/bin/env python3
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "run_gate1_questionnaire.py"


with tempfile.TemporaryDirectory() as td:
    project = Path(td) / "review"
    subprocess.run(["python3", str(RUNNER), "init", str(project), "--topic-id", "T-1", "--topic", "Test review"], check=True, capture_output=True)
    state_path = project / "protocol" / "gate1" / "questionnaire_state.json"
    state = json.loads(state_path.read_text())
    assert len(state["questions"]) == 25
    subprocess.run(["python3", str(RUNNER), "answer", str(project), "--question-id", "INTENT-02", "--pi-response", "Intervention review", "--review-type", "intervention"], check=True, capture_output=True)
    state = json.loads(state_path.read_text())
    assert "intervention" in state["modules_enabled"]
    assert "INTV-07" in {x["question_id"] for x in state["questions"]}
    status = subprocess.run(["python3", str(RUNNER), "status", str(project)], check=True, capture_output=True, text=True)
    payload = json.loads(status.stdout)
    assert payload["current_round"] == "round_1_core"
    state = json.loads(state_path.read_text())
    for item in state["questions"]:
        item["pi_response"] = item["pi_response"] or "Resolved test response"
        item["resolution_status"] = "resolved"
    state_path.write_text(json.dumps(state))
    gate1 = {"topic_id":"T-1","version":"1.0","date":"2026-01-01","status":"provisional","approval_statement":None,"review_type":"intervention","framework":"PICOS","primary_question":"Question","primary_estimand":{"population":"P","contrast_or_quantity":"I vs C","outcome":"O","time_horizon":"T"},"population":{"definition":"P","mixed_population_rule":"separate"},"focal_concept":{"type":"intervention","definition":"I"},"comparator_or_reference":None,"outcomes":[{"name":"O","role":"primary","definition":"O"}],"time_windows":[{"label":"T","definition":"T"}],"eligible_designs":["RCT"],"report_eligibility":{},"analysis_units":{"eligibility_unit":"study","synthesis_unit":"study"},"evidence_strata":[{"id":"S1","definition":"RCT"}],"non_pooling_rules":[],"governance":{"pi_decision_maker":True,"human_adjudication":"PI","amendment_rule":"dated"},"questionnaire_responses":[],"unresolved_items":[]}
    rulebook={"topic_id":"T-1","gate1_version":"1.0","status":"provisional","rules":[{"rule_id":"POP-01","domain":"population","stage":"both","criterion":"Eligible population","action_if_met":"include","action_if_uncertain":"retrieve","permitted_evidence_fields":["title","abstract","full_text"],"protocol_source":"Gate 1"},{"rule_id":"DESIGN-01","domain":"design","stage":"both","criterion":"Exclude reports outside the eligible design whitelist","action_if_met":"exclude","action_if_uncertain":"retrieve","permitted_evidence_fields":["title","abstract","publication_type","full_text"],"protocol_source":"Gate 1 DESIGN-01","closed_world_domain":True,"hard_exclusion":True,"a2_rescue_allowed":False,"eligible_values":["RCT"],"ineligible_values":["case report","editorial"]}],"ambiguity_policy":{"default_action":"retrieve","workload_may_narrow_criteria":False},"secondary_evidence_policy":{"citation_context_types":[]}}
    (project/"gate1.json").write_text(json.dumps(gate1)); (project/"rulebook.json").write_text(json.dumps(rulebook)); (project/"pico.md").write_text("# Test PICO\n")
    subprocess.run(["python3",str(RUNNER),"finalize",str(project),"--gate1-draft",str(project/"gate1.json"),"--rulebook-draft",str(project/"rulebook.json"),"--human-readable",str(project/"pico.md"),"--approval-statement","Approve Gate 1"],check=True,capture_output=True)
    verify=subprocess.run(["python3",str(RUNNER),"verify",str(project)],check=True,capture_output=True,text=True)
    assert json.loads(verify.stdout)["verified"] is True
    frozen=project/"protocol"/"gate1"/"v1.0"
    assert (frozen/"stage2-handoff.json").is_file()
    assert (frozen/"gate1-to-stage2-brief.md").is_file()
    assert json.loads((frozen/"stage2-handoff.json").read_text())["eligible_designs"] == ["RCT"]

print("Gate 1 questionnaire runner tests: PASS")
