#!/usr/bin/env python3
"""Prepare an auditable planning handoff; never fit an advanced statistical model."""
import hashlib, html, json
from pathlib import Path

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def family(name):
    n=name.lower()
    if 'ipd' in n or 'individual participant' in n:return 'IPD'
    if 'nma' in n or 'network' in n:return 'NMA'
    if 'regression' in n or 'subgroup' in n:return 'moderators'
    return 'custom'

COMMON=[
 {'field':'study_report_links','need':'Unique trial/report/arm IDs; link multiple reports and overlapping cohorts; distinguish RCT and observational designs.'},
 {'field':'outcome_time_estimand','need':'Outcome definitions, units, follow-up and time origin; ITT/per-protocol populations; original RR/OR/HR/MD/SMD, adjusted status and covariates.'},
 {'field':'effect_inputs','need':'Per-arm events and denominators or means/SD/n; or log effect and SE/CI. Record source page/table/quote, missingness and verification status; do not add overall totals to their component arms.'},
 {'field':'dependence','need':'Multi-arm/shared-control, repeated time/outcomes, crossover/cluster design and any required covariance/ICC information; obtain missing correlations or prespecify sensitivity ranges.'},
 {'field':'clinical_modifiers','need':'Eligibility, baseline risk/severity, dose, co-interventions, prior treatment, follow-up, geography and design; select clinically defensible modifiers before analysis.'}]
EXTRA={
 'NMA':[
 {'field':'network_nodes','need':'Clinically justified treatment-node definitions, doses and combination therapies; map every arm and connected component.'},
 {'field':'transitivity','need':'Compare distributions of effect modifiers across direct comparisons; justify joint randomizability and common treatment-effect scale.'},
 {'field':'network_diagnostics','need':'Assess connectivity, multi-arm correlations, direct/indirect evidence, local/global inconsistency and heterogeneity; document sparse loops and unidentifiable checks.'},
 {'field':'ranking','need':'Agree benefit direction, primary reference and ranking interpretation; P-score is not a probability of being best. Rank probabilities/rankograms require a separately specified compatible method.'}],
 'IPD':[
 {'field':'participant_access','need':'Obtain data-owner permission, ethics/data-use terms, secure transfer/storage and de-identification; do not send participant records through this plugin by default.'},
 {'field':'participant_dictionary','need':'Participant/study IDs, treatment allocation, baseline modifiers, outcomes/time/censoring, missingness codes, harmonization rules and aggregate reconciliation.'},
 {'field':'ipd_model','need':'Choose one-stage or two-stage approach; within-study centering for interactions, clustering, missing-data assumptions and validation against published aggregates.'}],
 'moderators':[
 {'field':'moderator_plan','need':'Specify effect modifiers and coding before fitting; study counts/support, ecological bias, collinearity, interactions, multiplicity and subgroup comparability.'}],
 'custom':[
 {'field':'method_specification','need':'Medical data scientist must specify estimand, likelihood, dependency structure, assumptions, required inputs and diagnostics for this requested method; do not infer unsupported choices.'}]}
TOOLS={
 'NMA':['R and netmeta as candidates for frequentist NMA; verify installed version, model, multi-arm treatment and diagnostic support before use.','For Bayesian requests, scientist selects an appropriate engine and specifies priors, convergence and posterior checks; none is installed or executed by this handoff.'],
 'IPD':['Scientist-selected R/Python/Stata or other validated environment; choose secure infrastructure and appropriate mixed/survival models after data assessment.'],
 'moderators':['R/metafor as a candidate; scientist verifies version, model assumptions and support for the planned dependency structure.'],
 'custom':['Scientist selects and validates software after agreeing a full statistical specification; no tool compatibility is presumed.']}

def generate(state,decision,dest):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False)
    artifacts=state['artifacts'];plans=[]
    for i in decision['artifact_hashes']:
        a=artifacts[i]
        if a['kind']=='analysis_plan':plans.append({'artifact_id':i,'path':a['path'],'sha256':a['sha256'],'specification':json.loads(Path(a['path']).read_text())})
    methods=[]
    for name in decision['methods']:
        f=family(name)
        methods.append({'requested_method':name,'family':f,'extra_information':COMMON+EXTRA[f],
          'candidate_tools':TOOLS[f],
          'model_to_agree':['Frequentist/Bayesian framework, effect measure and direction, random/fixed effects, heterogeneity estimator and interval method.','Design strata: preserve RCT/cohort separation unless explicitly justified; no automatic pooling.','Zero events, missing SD/correlations, sparse comparisons, dependent estimates and sensitivity assumptions.'],
          'diagnostics_and_sensitivity':['Check input consistency, estimability, heterogeneity, small-study effects only when defensible; distinguish non-assessable from no evidence of a problem.','Prespecify exclusions, alternative definitions and model sensitivity; document post-hoc changes.'],
          'requested_outputs':['Feasibility memorandum FIRST: proceed / conditional / do not proceed / insufficient information, with evidence and alternatives; scientist/PI review before advanced execution','Analysis plan with dated decisions and amendments','Validated source-linked dataset and data dictionary','Versioned code, software versions, seed when relevant and session/dependency record','Effect estimates with CI/CrI and model diagnostics; method-appropriate figures/tables','Limitations and result-linked certainty handoff; network certainty requires separate appropriate assessment, not automatic reuse of pairwise GRADE.']})
    obj={'schema_version':'1.7.1','document_type':'advanced_analysis_handoff_plan','status':'draft_for_medical_data_scientist_review',
      'advanced_analysis_executed':False,'decision':decision,'review_mode':state['mode'],
      'scope':'Planning and local handoff only. Basic pairwise analyses and their GRADE remain separate from future external analyses.',
      'objectives_estimands_and_pico':plans,
      'available_inputs':[{'artifact_id':i,**a} for i,a in artifacts.items() if i in decision['artifact_hashes'] or a['kind'] in {'grade','handoff'}],
      'completed_basic_runs':state['runs'],'documented_nonanalysis':state.get('no_analyses',{}),
      'methods':methods,
      'collection_checklist_status':'Requirements to reconcile against available source data; presence here does not assert information is missing or verified.',
      'unresolved_decisions':['Confirm primary outcomes, comparison, time window and estimand from the linked plan; missing specifications remain TBD.','Medical data scientist to mark each collection requirement available/verified, unavailable or not applicable, with source and rationale.','Agree final model, tools/versions, validation and output scope before execution.'],
      'responsibilities':{'PI':'Confirm clinical scope, nodes, modifiers and final statistical plan.','medical_data_scientist':'Reconcile data requirements, validate data/software, finalize model/diagnostics and execute only after authorization.','plugin':'Export source-linked planning materials and retain uncertainties; no advanced fitting or external sending.'},
      'handoff_receipt':'not_sent_or_acknowledged','grade_boundary':'Finalize current pairwise/narrative GRADE now; reassess affected certainty and SoF after any separately approved external results.'}
    memo={'document_type':'advanced_analysis_feasibility_memorandum','status':'draft_not_assessed',
      'conclusion':'not_assessed','advanced_execution_authorized':False,
      'permitted_conclusions':['proceed','conditional','do_not_proceed','insufficient_information'],
      'required_first_deliverable':True,
      'existing_plan_feasibility_notes':[{'artifact_id':p['artifact_id'],'notes':p['specification'].get('feasibility','Not yet assessed in linked plan')} for p in plans],
      'assessment_requirements':['Define a clinically useful estimand and candidate interventions before selecting a method.','Reconcile available versus missing source-verified data, units, time windows, design and dependence.','For NMA: assess actual treatment nodes, outcome-specific edges/connectivity, transitivity and identifiable consistency diagnostics. A broad two-node direct comparison supplies no additional multi-treatment indirect ranking information; do not split doses merely to manufacture nodes.','For IPD: assess access, consent/governance, harmonization and secure infrastructure; no access assumed.','Document reasons, source anchors, unresolved issues, remediation, alternatives including pairwise/narrative synthesis and responsible reviewers.'],
      'review':{'scientist':None,'PI':None,'date':None,'decision_rationale':None},
      'boundary':'Draft requirements, not an automatic feasibility verdict. Obtain documented scientist/PI review of feasibility and final specification before any advanced execution; this plugin does not execute advanced models.'}
    obj['feasibility_memorandum']=memo
    (dest/'feasibility-memorandum.json').write_text(json.dumps(memo,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    memo_text='# Advanced-analysis feasibility memorandum\n\nDRAFT: not assessed; no advanced execution authorized.\n\nFirst deliverable before final statistical specification or model fitting. Record proceed / conditional / do not proceed / insufficient information with source-linked reasons.\n\n'+'\n'.join('- '+x for x in memo['assessment_requirements'])+'\n\nExisting linked-plan notes (not newly adjudicated):\n'+json.dumps(memo['existing_plan_feasibility_notes'],ensure_ascii=False,indent=2)+'\n\nScientist / PI / date / rationale: pending.\n'
    (dest/'feasibility-memorandum.md').write_text(memo_text,encoding='utf-8')
    (dest/'analysis-handoff-plan.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    sections=['# Advanced analysis handoff plan','Status: DRAFT - scientist review required; no advanced analysis executed.',obj['scope'],'## Research questions, estimands and existing analysis plans',json.dumps(plans,ensure_ascii=False,indent=2),'## Available evidence and source manifest',json.dumps(obj['available_inputs'],ensure_ascii=False,indent=2)]
    for m in methods:
        sections+=['## '+m['requested_method'],'### Extra information to collect or reconcile']
        sections+=['- '+r['field']+': '+r['need'] for r in m['extra_information']]
        for key in ['candidate_tools','model_to_agree','diagnostics_and_sensitivity','requested_outputs']:
            sections+=['### '+key.replace('_',' ')]+['- '+x for x in m[key]]
    sections+=['## Feasibility memorandum first',memo_text,'## Open decisions']+['- '+x for x in obj['unresolved_decisions']]+['## Responsibilities',json.dumps(obj['responsibilities'],indent=2),'## Certainty and delivery boundary',obj['grade_boundary'],'Receipt: '+obj['handoff_receipt']]
    text='\n\n'.join(sections)+'\n';(dest/'analysis-handoff-plan.md').write_text(text,encoding='utf-8')
    (dest/'analysis-handoff-plan.html').write_text('<meta charset="utf-8"><title>Advanced analysis handoff plan</title><pre style="white-space:pre-wrap">'+html.escape(text)+'</pre>',encoding='utf-8')
    return {'directory':str(dest.resolve()),'decision_id':decision['decision_id'],'files':{str(p.resolve()):digest(p) for p in dest.iterdir() if p.is_file()},'advanced_analysis_executed':False}
