#!/usr/bin/env python3
"""Stateful Gate 1 questionnaire runner and freeze manager.

The runner controls questionnaire completeness and provenance. It does not invent
clinical content: a human/AI collaboration supplies answers and draft artifacts,
and the runner validates and freezes them after explicit PI approval.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path


CORE_QUESTIONS = [
    ("INTENT-01", "What decision, uncertainty, or evidence gap should the review address, and who will use it?"),
    ("INTENT-02", "What is the primary review type and framework?"),
    ("INTENT-03", "Is meta-analysis required, optional where compatible, or outside scope?"),
    ("POP-01", "Define the eligible condition spectrum, phenotype, stage, severity, and presentation."),
    ("POP-02", "Define participant boundaries, prior treatment, comorbidities, and justified exclusions."),
    ("POP-03", "What diagnostic authority or ascertainment is required?"),
    ("POP-04", "How will mixed populations be handled?"),
    ("SCOPE-01", "Define eligible settings and geographic boundaries."),
    ("FOCAL-01", "Operationally define the focal intervention, exposure, test, factor, or construct."),
    ("COMP-01", "Define eligible comparators, reference standards, or why none is required."),
    ("EST-01", "State the primary estimand or descriptive quantity."),
    ("OUT-01", "Which outcomes determine review eligibility and which are synthesis outcomes?"),
    ("OUT-02", "Define outcome hierarchy and accepted definitions or instruments."),
    ("TIME-01", "Define time origin, ascertainment windows, outcome windows, and selection hierarchy."),
    ("DESIGN-01", "List eligible study designs and which must remain separate."),
    ("UNIT-01", "Define eligibility and analysis units, including special designs if applicable."),
    ("REPORT-01", "Define eligible evidence sources and publication status."),
    ("REPORT-02", "Define report-to-study linkage and source-selection rules."),
    ("QUANT-01", "Separate systematic-review eligibility from quantitative-synthesis eligibility."),
    ("LIMIT-01", "Define date or era restrictions and their justification."),
    ("LIMIT-02", "Define language and translation policy."),
    ("HET-01", "Prespecify a limited set of clinically justified subgroups."),
    ("POOL-01", "Define incompatibilities that preclude pooling."),
    ("GOV-01", "Define human adjudication and verification roles."),
    ("GOV-02", "Define approval wording, versioning, and amendment rules."),
]

MODULES = {
    "intervention": ["INTV-01", "INTV-02", "INTV-03", "INTV-04", "INTV-05", "INTV-06", "INTV-07"],
    "exposure_etiology": ["EXPO-01", "EXPO-02", "EXPO-03", "EXPO-04", "EXPO-05", "EXPO-06"],
    "diagnostic_accuracy": ["DIAG-01", "DIAG-02", "DIAG-03", "DIAG-04", "DIAG-05", "DIAG-06"],
    "prognosis_prediction": ["PROG-01", "PROG-02", "PROG-03", "PROG-04", "PROG-05", "PROG-06"],
    "prevalence_incidence": ["PREV-01", "PREV-02", "PREV-03", "PREV-04", "PREV-05"],
    "qualitative": ["QUAL-01", "QUAL-02", "QUAL-03", "QUAL-04", "QUAL-05"],
    "reporting_representation": ["EQUITY-01", "EQUITY-02", "EQUITY-03", "EQUITY-04", "EQUITY-05", "EQUITY-06"],
}

MODULE_TEXT = {
    "INTV-01": "Define the intervention role.", "INTV-02": "Define class, agent, dose, route, duration, and delivery.",
    "INTV-03": "Define intervention timing.", "INTV-04": "Define allowed and prohibited co-interventions.",
    "INTV-05": "Define adjacent interventions and target-condition requirements.", "INTV-06": "Define comparator nodes.",
    "INTV-07": "Define the preferred treatment-effect estimand.",
    "EXPO-01": "Define exposure intensity, duration, and ascertainment.", "EXPO-02": "Define exposure window and time-varying status.",
    "EXPO-03": "Define incident/prevalent exposure and washout/new-user rules.", "EXPO-04": "Define the unexposed comparator.",
    "EXPO-05": "Define minimum confounder adjustment.", "EXPO-06": "Address reverse causality and time-related biases.",
    "DIAG-01": "Define the target condition.", "DIAG-02": "Define index-test role, version, threshold, and intended use.",
    "DIAG-03": "Define acceptable reference standards.", "DIAG-04": "Define verification requirements.",
    "DIAG-05": "Define reconstructable or reported accuracy data.", "DIAG-06": "Define eligible participant-selection designs.",
    "PROG-01": "Define index time and disease state.", "PROG-02": "Define prognostic factor/model measurement.",
    "PROG-03": "Define outcome horizon and competing risks.", "PROG-04": "Define inception-cohort requirements.",
    "PROG-05": "Define minimum adjustment.", "PROG-06": "Separate development, validation, updating, and impact studies.",
    "PREV-01": "Define the case definition.", "PREV-02": "Define sampling-frame requirements.",
    "PREV-03": "Define numerator and denominator.", "PREV-04": "Define the prevalence/incidence measure.",
    "PREV-05": "Define calendar period and observation duration.",
    "QUAL-01": "Define the phenomenon of interest.", "QUAL-02": "Define context and perspective.",
    "QUAL-03": "Define eligible qualitative designs.", "QUAL-04": "Define separability of qualitative findings.",
    "QUAL-05": "Define the synthesis approach.",
    "EQUITY-01": "Define the reporting or representation construct.", "EQUITY-02": "Define demographic dimensions kept distinct.",
    "EQUITY-03": "Define source categories and harmonization.", "EQUITY-04": "Define benchmark matching.",
    "EQUITY-05": "Define treatment of nonreporting.", "EQUITY-06": "Define intersectional analyses and adequacy thresholds.",
}

ALIASES = {
    "intervention": "intervention", "pico": "intervention", "picos": "intervention",
    "exposure": "exposure_etiology", "etiology": "exposure_etiology", "exposure_etiology": "exposure_etiology", "peco": "exposure_etiology",
    "diagnostic": "diagnostic_accuracy", "diagnostic_accuracy": "diagnostic_accuracy",
    "prognosis": "prognosis_prediction", "prediction": "prognosis_prediction", "prognosis_prediction": "prognosis_prediction",
    "prevalence": "prevalence_incidence", "incidence": "prevalence_incidence", "prevalence_incidence": "prevalence_incidence",
    "qualitative": "qualitative", "pico_qualitative": "qualitative",
    "reporting": "reporting_representation", "representation": "reporting_representation", "reporting_representation": "reporting_representation",
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def state_path(project: Path) -> Path:
    return project / "protocol" / "gate1" / "questionnaire_state.json"


def load(project: Path) -> tuple[Path, dict]:
    path = state_path(project)
    if not path.exists():
        raise SystemExit(f"Questionnaire not initialized: {path}")
    return path, json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, state: dict) -> None:
    state["updated_at_utc"] = now()
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def question(question_id: str, text: str, domain: str, conditional: bool = False) -> dict:
    return {
        "question_id": question_id, "domain": domain, "question_text": text,
        "conditional": conditional, "pi_response": None, "ai_interpretation": None,
        "resolution_status": "pending", "downstream_effect": None, "requires_follow_up": False,
    }


def enable_module(state: dict, module: str) -> None:
    module = ALIASES.get(module.lower(), module.lower())
    if module not in MODULES:
        raise SystemExit(f"Unknown module: {module}")
    if module not in state["modules_enabled"]:
        state["modules_enabled"].append(module)
    present = {q["question_id"] for q in state["questions"]}
    for qid in MODULES[module]:
        if qid not in present:
            state["questions"].append(question(qid, MODULE_TEXT[qid], module, True))


def completeness(state: dict) -> tuple[list[str], list[str]]:
    pending, malformed_unresolved = [], []
    for q in state["questions"]:
        status = q.get("resolution_status")
        if status == "pending":
            pending.append(q["question_id"])
        elif status == "unresolved" and not q.get("downstream_effect"):
            malformed_unresolved.append(q["question_id"])
    return pending, malformed_unresolved


def gate1_errors(data: dict) -> list[str]:
    required = {"topic_id", "version", "date", "status", "review_type", "framework", "primary_question", "primary_estimand", "population", "focal_concept", "outcomes", "time_windows", "eligible_designs", "report_eligibility", "analysis_units", "evidence_strata", "non_pooling_rules", "governance", "questionnaire_responses", "unresolved_items"}
    errors = [f"missing Gate 1 field: {key}" for key in sorted(required - set(data))]
    if data.get("status") != "approved": errors.append("Gate 1 status must be approved at freeze")
    if not data.get("approval_statement"): errors.append("approval_statement is required")
    for key in ("outcomes", "time_windows", "eligible_designs", "evidence_strata", "questionnaire_responses"):
        if not data.get(key): errors.append(f"{key} must not be empty")
    return errors


def rulebook_errors(data: dict) -> list[str]:
    required={"topic_id","gate1_version","status","rules","ambiguity_policy","secondary_evidence_policy"}; errors=[f"missing rulebook field: {key}" for key in sorted(required-set(data))]
    seen=set(); rule_required={"rule_id","domain","stage","criterion","action_if_met","action_if_uncertain","permitted_evidence_fields","protocol_source"}
    for index,rule in enumerate(data.get("rules") or []):
        missing=sorted(rule_required-set(rule))
        if missing: errors.append(f"rule {index} missing: {', '.join(missing)}")
        rid=rule.get("rule_id")
        if rid in seen: errors.append(f"duplicate rule_id: {rid}")
        seen.add(rid)
        if rule.get("stage") not in {"title_abstract","full_text","both"}: errors.append(f"invalid rule stage: {rid}")
        if not rule.get("permitted_evidence_fields"): errors.append(f"rule has no permitted evidence fields: {rid}")
    if not data.get("rules"): errors.append("rulebook.rules must not be empty")
    return errors


def closed_world_errors(gate1: dict, rulebook: dict) -> list[str]:
    errors=[]
    rules=rulebook.get("rules") or []
    required_domains={"design": gate1.get("eligible_designs") or []}
    report=gate1.get("report_eligibility") or {}
    report_types=report.get("eligible_types") or report.get("included") or []
    if isinstance(report_types,str): report_types=[report_types]
    if report_types: required_domains["report_type"]=report_types
    for domain,eligible in required_domains.items():
        candidates=[r for r in rules if r.get("domain")==domain and r.get("closed_world_domain") is True]
        if not candidates:
            errors.append(f"missing closed-world {domain} rule for eligible values: {eligible}")
            continue
        rule=candidates[0]
        if rule.get("action_if_met")!="exclude" or rule.get("hard_exclusion") is not True or rule.get("a2_rescue_allowed") is not False:
            errors.append(f"closed-world {domain} rule must be a hard exclusion with A2 rescue disabled")
        if not set(str(x).casefold() for x in eligible).issubset(set(str(x).casefold() for x in rule.get("eligible_values") or [])):
            errors.append(f"closed-world {domain} whitelist does not cover all Gate 1 eligible values")
    return errors


def build_stage2_handoff(gate1: dict, rulebook: dict, gate1_path: Path, rulebook_path: Path, approval_statement: str) -> tuple[dict, str]:
    """Create a readable and machine-readable semantic handoff without inventing search syntax."""
    include_rules, exclude_rules = [], []
    for rule in rulebook.get("rules") or []:
        target = exclude_rules if rule.get("action_if_met") == "exclude" else include_rules
        target.append({"rule_id": rule.get("rule_id"), "domain": rule.get("domain"), "criterion": rule.get("criterion")})
    report_eligibility = gate1.get("report_eligibility") or {}
    eligible_report_types = report_eligibility.get("eligible_types") or report_eligibility.get("included") or []
    if isinstance(eligible_report_types, str):
        eligible_report_types = [eligible_report_types]
    handoff = {
        "topic_id": gate1["topic_id"], "gate1_version": gate1["version"],
        "gate1_sha256": sha256(gate1_path), "rulebook_sha256": sha256(rulebook_path),
        "framework": gate1["framework"], "primary_question": gate1["primary_question"],
        "primary_estimand": gate1["primary_estimand"],
        "structured_elements": {"population": gate1.get("population"), "focal_concept": gate1.get("focal_concept"), "comparator_or_reference": gate1.get("comparator_or_reference")},
        "inclusion_criteria": include_rules, "exclusion_criteria": exclude_rules,
        "eligible_designs": gate1.get("eligible_designs") or [], "eligible_report_types": eligible_report_types,
        "outcomes": gate1.get("outcomes") or [], "time_windows": gate1.get("time_windows") or [],
        "evidence_strata": gate1.get("evidence_strata") or [], "non_pooling_rules": gate1.get("non_pooling_rules") or [],
        "search_implications": [
            "Gate 1 fixes semantic scope but does not authorize or freeze database syntax.",
            "Stage 2 must propose one primary search strategy, ask whether the PI wants adjustments and which framework elements to include, and freeze only the final single-strategy block selection.",
            "Every term requires source provenance and a documented include, reject, or defer decision.",
            "Exact database translations require PRESS-style human peer review and sentinel-study validation before freezing."
        ],
        "unresolved_items": gate1.get("unresolved_items") or [],
        "pi_approval": {"statement": approval_statement, "timestamp": now()}
    }
    lines = [
        f"# Gate 1 to Stage 2 brief — {gate1['topic_id']} v{gate1['version']}", "",
        f"**Approved question:** {gate1['primary_question']}", "",
        f"**Framework:** {gate1['framework']}", "", "## Primary estimand", "",
        json.dumps(gate1.get("primary_estimand"), ensure_ascii=False, indent=2), "", "## Inclusion criteria", ""
    ]
    lines.extend(f"- {x['rule_id']} ({x['domain']}): {x['criterion']}" for x in include_rules)
    lines.extend(["", "## Exclusion criteria", ""])
    lines.extend(f"- {x['rule_id']} ({x['domain']}): {x['criterion']}" for x in exclude_rules)
    lines.extend(["", "## Eligible designs and report forms", "", f"- Designs: {', '.join(gate1.get('eligible_designs') or [])}", f"- Report forms: {', '.join(eligible_report_types) if eligible_report_types else 'As operationalized in the approved rulebook'}", "", "## Search-design implications", ""])
    lines.extend(f"- {x}" for x in handoff["search_implications"])
    lines.extend(["", "## Unresolved items", ""])
    lines.extend(f"- {x.get('item')}: {x.get('downstream_effect')}" for x in handoff["unresolved_items"])
    if not handoff["unresolved_items"]: lines.append("- None recorded.")
    lines.extend(["", f"**PI approval:** {approval_statement}", ""])
    return handoff, "\n".join(lines)


def cmd_init(args: argparse.Namespace) -> int:
    project = Path(args.project_dir).expanduser().resolve()
    path = state_path(project)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists(): raise SystemExit(f"Refusing to overwrite: {path}")
    state = {
        "schema_version": 1, "topic_id": args.topic_id, "topic": args.topic,
        "created_at_utc": now(), "updated_at_utc": now(), "status": "collecting_core",
        "modules_enabled": [], "approval_statement": None, "questions": [question(qid, text, qid.split("-")[0]) for qid, text in CORE_QUESTIONS],
        "events": [{"event": "initialized", "timestamp": now()}],
    }
    save(path, state); print(path); return 0


def cmd_answer(args: argparse.Namespace) -> int:
    path, state = load(Path(args.project_dir).expanduser().resolve())
    target = next((q for q in state["questions"] if q["question_id"] == args.question_id), None)
    if target is None: raise SystemExit(f"Unknown or inactive question: {args.question_id}")
    target.update({"pi_response": args.pi_response, "ai_interpretation": args.ai_interpretation, "resolution_status": args.resolution_status, "downstream_effect": args.downstream_effect, "requires_follow_up": args.resolution_status == "unresolved"})
    if args.question_id == "INTENT-02" and args.review_type:
        state["review_type"] = ALIASES.get(args.review_type.lower(), args.review_type.lower())
        if state["review_type"] != "mixed": enable_module(state, state["review_type"])
    state["events"].append({"event": "answer_recorded", "question_id": args.question_id, "timestamp": now()})
    save(path, state); return cmd_status(args)


def cmd_enable(args: argparse.Namespace) -> int:
    path, state = load(Path(args.project_dir).expanduser().resolve())
    enable_module(state, args.module)
    state["events"].append({"event": "module_enabled", "module": args.module, "timestamp": now()})
    save(path, state); return 0


def cmd_status(args: argparse.Namespace) -> int:
    _, state = load(Path(args.project_dir).expanduser().resolve())
    pending, malformed = completeness(state)
    if any(not q.get("conditional") and q["resolution_status"] == "pending" for q in state["questions"]): round_name = "round_1_core"
    elif pending: round_name = "round_2_conditional"
    elif malformed or any(q["resolution_status"] == "unresolved" for q in state["questions"]): round_name = "round_3_resolution"
    else: round_name = "ready_for_draft_validation"
    payload = {"topic_id": state["topic_id"], "status": state["status"], "current_round": round_name, "modules_enabled": state["modules_enabled"], "pending_count": len(pending), "pending_question_ids": pending, "unresolved_without_consequence": malformed, "next_questions": [q for q in state["questions"] if q["question_id"] in pending[: getattr(args, "limit", 8)]]}
    print(json.dumps(payload, indent=2, ensure_ascii=False)); return 0 if not malformed else 2


def cmd_finalize(args: argparse.Namespace) -> int:
    project = Path(args.project_dir).expanduser().resolve(); path, state = load(project)
    pending, malformed = completeness(state)
    if pending or malformed:
        raise SystemExit(f"Cannot finalize; pending={pending}, unresolved_without_consequence={malformed}")
    gate1 = json.loads(Path(args.gate1_draft).read_text(encoding="utf-8"))
    rulebook = json.loads(Path(args.rulebook_draft).read_text(encoding="utf-8"))
    if gate1.get("topic_id") != state["topic_id"] or rulebook.get("topic_id") != state["topic_id"]:
        raise SystemExit("Topic ID mismatch among questionnaire, Gate 1, and rulebook")
    gate1["status"] = "approved"; gate1["approval_statement"] = args.approval_statement
    gate1["questionnaire_responses"] = [{k: q.get(k) for k in ("question_id", "pi_response", "ai_interpretation", "resolution_status", "downstream_effect")} for q in state["questions"]]
    gate1["unresolved_items"] = [{"item": q["question_id"], "downstream_effect": q["downstream_effect"]} for q in state["questions"] if q["resolution_status"] == "unresolved"]
    rulebook["status"] = "approved"
    if rulebook.get("gate1_version") != gate1.get("version"):
        raise SystemExit("Gate 1 and rulebook version mismatch")
    errors = gate1_errors(gate1) + rulebook_errors(rulebook) + closed_world_errors(gate1, rulebook)
    if errors: raise SystemExit("; ".join(errors))
    out = project / "protocol" / "gate1" / f"v{gate1['version']}"; out.mkdir(parents=True, exist_ok=True)
    outputs = {"gate1": out / "gate1-specification.json", "rulebook": out / "eligibility-rulebook.json", "human_readable": out / "pico.md", "stage2_handoff": out / "stage2-handoff.json", "stage2_brief": out / "gate1-to-stage2-brief.md"}
    for destination in outputs.values():
        if destination.exists(): raise SystemExit(f"Refusing to overwrite frozen artifact: {destination}")
    outputs["gate1"].write_text(json.dumps(gate1, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    outputs["rulebook"].write_text(json.dumps(rulebook, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    shutil.copy2(Path(args.human_readable), outputs["human_readable"])
    handoff, brief = build_stage2_handoff(gate1, rulebook, outputs["gate1"], outputs["rulebook"], args.approval_statement)
    outputs["stage2_handoff"].write_text(json.dumps(handoff, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    outputs["stage2_brief"].write_text(brief, encoding="utf-8")
    manifest = {"schema_version": 1, "topic_id": state["topic_id"], "version": gate1["version"], "status": "approved", "approval_statement": args.approval_statement, "frozen_at_utc": now(), "artifacts": {name: {"path": str(file), "sha256": sha256(file)} for name, file in outputs.items()}}
    manifest_path = out / "gate1_freeze_manifest.json"; manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    state["status"] = "approved"; state["approval_statement"] = args.approval_statement; state["freeze_manifest"] = str(manifest_path)
    state["events"].append({"event": "gate1_frozen", "version": gate1["version"], "timestamp": now()}); save(path, state)
    print(json.dumps(manifest, indent=2, ensure_ascii=False)); return 0


def cmd_verify(args: argparse.Namespace) -> int:
    _, state = load(Path(args.project_dir).expanduser().resolve())
    manifest_path = Path(state.get("freeze_manifest") or "")
    if not manifest_path.exists(): raise SystemExit("No freeze manifest recorded")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")); errors = []
    for name, item in manifest["artifacts"].items():
        artifact = Path(item["path"])
        if not artifact.exists() or sha256(artifact) != item["sha256"]: errors.append(name)
    print(json.dumps({"manifest": str(manifest_path), "verified": not errors, "failed_artifacts": errors}, indent=2))
    return 0 if not errors else 2


def main() -> int:
    parser = argparse.ArgumentParser(description="Run and freeze the standardized Gate 1 questionnaire")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init"); p.add_argument("project_dir"); p.add_argument("--topic-id", required=True); p.add_argument("--topic", required=True); p.set_defaults(func=cmd_init)
    p = sub.add_parser("answer"); p.add_argument("project_dir"); p.add_argument("--question-id", required=True); p.add_argument("--pi-response", required=True); p.add_argument("--ai-interpretation"); p.add_argument("--resolution-status", choices=["resolved", "unresolved", "not_applicable"], default="resolved"); p.add_argument("--downstream-effect"); p.add_argument("--review-type"); p.set_defaults(func=cmd_answer, limit=8)
    p = sub.add_parser("enable-module"); p.add_argument("project_dir"); p.add_argument("module"); p.set_defaults(func=cmd_enable)
    p = sub.add_parser("status"); p.add_argument("project_dir"); p.add_argument("--limit", type=int, default=8); p.set_defaults(func=cmd_status)
    p = sub.add_parser("finalize"); p.add_argument("project_dir"); p.add_argument("--gate1-draft", required=True); p.add_argument("--rulebook-draft", required=True); p.add_argument("--human-readable", required=True); p.add_argument("--approval-statement", required=True); p.set_defaults(func=cmd_finalize)
    p = sub.add_parser("verify"); p.add_argument("project_dir"); p.set_defaults(func=cmd_verify)
    return args.func(args) if (args := parser.parse_args()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
