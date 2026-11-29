#!/usr/bin/env python3
"""SR-first reporting sidecar. Standard library only; never edits Stage 1–4."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from datetime import datetime, timezone

REGISTRY = {
    'PRISMA-2020': ('2020', 'https://www.prisma-statement.org/prisma-2020',
        '1:Review title|2:Abstract|3:Rationale|4:Question|5:Eligibility|6:Sources|7:Queries|8:Selection process|9:Extraction process|10a:Outcomes|10b:Other variables|11:Bias methods|12:Effect measures|13a:Synthesis eligibility|13b:Data preparation|13c:Displays|13d:Synthesis methods|13e:Heterogeneity exploration|13f:Sensitivity methods|14:Missing-result bias methods|15:Certainty methods|16a:Selection results|16b:Excluded reports|17:Study characteristics|18:Bias results|19:Study effects|20a:Synthesis characteristics|20b:Synthesis results|20c:Heterogeneity findings|20d:Sensitivity findings|21:Missing-result bias findings|22:Certainty findings|23a:Interpretation|23b:Evidence limitations|23c:Review limitations|23d:Implications|24a:Registration|24b:Protocol access|24c:Amendments|25:Support|26:Interests|27:Data and code'),
    'PRISMA-S': ('2021', 'https://www.prisma-statement.org/prisma-search',
        '1:Databases and interfaces|2:Joint searches|3:Registries|4:Web sources|5:Citation methods|6:Contacts|7:Other methods|8:Exact queries|9:Limits|10:Filters|11:Reused strategies|12:Updates|13:Search dates|14:Peer review|15:Source counts|16:Deduplication'),
    'PRISMA-ScR': ('2018', 'https://www.prisma-statement.org/scoping',
        '1:Review title|2:Abstract|3:Rationale|4:Questions|5:Protocol|6:Eligibility|7:Sources|8:Query|9:Selection process|10:Charting process|11:Variables|12:Appraisal methods|13:Synthesis methods|14:Selection results|15:Evidence characteristics|16:Appraisal results|17:Source results|18:Synthesis results|19:Evidence summary|20:Limitations|21:Conclusions|22:Funding'),
    'PRISMA-P': ('2015', 'https://www.prisma-statement.org/protocols',
        '1a:Protocol title|1b:Update identity|2:Registration|3a:Author details|3b:Contributions|4:Amendments|5a:Support sources|5b:Sponsor|5c:Supporter role|6:Rationale|7:Question|8:Eligibility|9:Sources|10:Draft query|11a:Data management|11b:Selection|11c:Extraction|12:Variables|13:Outcomes|14:Bias appraisal|15a:Quantitative criteria|15b:Quantitative methods|15c:Additional analyses|15d:Alternative synthesis|16:Meta-bias|17:Certainty'),
    'PRISMA-NMA': ('2015', 'https://www.prisma-statement.org/nma',
        '1:Network review title|2:Abstract|3:Rationale|4:Question|5:Protocol|6:Eligibility|7:Sources|8:Query|9:Selection|10:Collection|11:Variables|12:Bias methods|13:Measures|14:Synthesis methods|S1:Network geometry methods|S2:Inconsistency methods|15:Across-study bias methods|16:Additional methods|17:Selection results|18:Study characteristics|S3:Network geometry display|S4:Network geometry findings|19:Study bias|20:Study results|21:Synthesis results|S5:Inconsistency findings|22:Across-study bias findings|23:Additional results|24:Evidence summary|25:Limitations|26:Conclusions|27:Funding'),
    'PRISMA-DTA': ('2018', 'https://www.prisma-statement.org/dta', ''),
    'PRISMA-IPD': ('2015', 'https://www.prisma-statement.org/ipd', ''),
    'PRISMA-Harms': ('2016', 'https://www.prisma-statement.org/harms', ''),
}
STATES = {'reported', 'partial', 'missing', 'not_applicable', 'pending'}
MEASURES = {'OR', 'RR', 'HR', 'RD', 'MD', 'SMD', 'other', 'unclear'}

def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))

def write(p, data):
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def catalog(key):
    version, url, spec = REGISTRY[key]
    return {'guideline': key, 'version': version, 'official_url': url,
            'wording': 'operational_labels_not_official_text',
            'items': [{'id': x.split(':', 1)[0], 'label': x.split(':', 1)[1]}
                      for x in spec.split('|') if x]}

def select(review_type, target, synthesis, ipd=False, harms=False):
    main = 'PRISMA-P' if target == 'protocol' else ('PRISMA-ScR' if review_type == 'scoping' else 'PRISMA-2020')
    keys = [main]
    if target != 'protocol':
        keys.append('PRISMA-S')
        if review_type == 'diagnostic': keys.append('PRISMA-DTA')
        if synthesis == 'network': keys.append('PRISMA-NMA')
        if ipd: keys.append('PRISMA-IPD')
        if harms: keys.append('PRISMA-Harms')
    return keys

def collection_hint(key, item):
    # Reporting collection hints only. Never operational instructions to upstream stages.
    if key == 'PRISMA-S': return [2, 3, 4], 'searches/; screening/; citation-search logs'
    if key == 'PRISMA-P': return [1], 'protocol/ and approved specification'
    if key == 'PRISMA-2020':
        if item in {'3','4','5','10a','10b','24a','24b','24c'}: return [1, 6], 'protocol/; amendments'
        if item in {'6','7'}: return [2], 'searches/'
        if item in {'8','16a','16b'}: return [3,4,6], 'screening/; retrieval/; PRISMA state'
        if item in {'9','11','12','13a','13b','13c','13d','13e','13f','14','15','17','18','19','20a','20b','20c','20d','21','22'}: return [5], 'extraction/; analysis/; appraisal/'
    return [5,6], 'reporting/; protocol/; source evidence as applicable'

def init(root, review_type, target, synthesis, ipd=False, harms=False):
    root = Path(root)
    if root.exists() and any(root.iterdir()): raise ValueError('sidecar must be new and empty')
    if target == 'protocol' and review_type == 'scoping':
        raise ValueError('scoping protocol needs a custom, PI-confirmed reporting plan')
    if review_type == 'scoping' and synthesis == 'network':
        raise ValueError('scoping/network combination needs explicit scope resolution')
    root.mkdir(parents=True, exist_ok=True)
    keys = select(review_type, target, synthesis, ipd, harms)
    profile = {'schema_version':'1.0', 'workflow_version':'1.8.0', 'profile_revision':1,
               'review_type':review_type, 'target':target, 'synthesis':synthesis,
               'ipd':ipd, 'harms':harms, 'guidelines':keys, 'main_guideline':keys[0],
               'selection_status':'proposed', 'selection_reason':'review type and report target',
               'confirmed_by':'', 'confirmed_at':'', 'upstream_policy':'read_only_v1.5.1'}
    write(root/'profile.json', profile)
    write(root/'catalog-lock.json', {'profile_sha256_at_creation':digest(root/'profile.json'), 'catalogs':{}})
    write(root/'checklist.json', [])
    write(root/'requirements.json', [])
    for key in keys: install_catalog(root, catalog(key), initial=True)
    write(root/'analysis-capabilities.json', {
        'built_in_ma_engine':False, 'baseline':'v1.5.1',
        'bundled_pairwise_runner':True, 'pairwise_backend':'R/metafor (explicit external runtime)',
        'runner':'scripts/run_pairwise.py', 'validated_measures':['OR','RR','RD','MD','SMD'],
        'validated_methods':['FE','DL','REML'], 'inference':'normal-z 95% CI',
        'source_verification':'publication-first text/table reconciliation and per-number source mapping',
        'stage56_controller':'scripts/stage56_workflow.py', 'workflow_review_modes':['production','review','simulation'],
        'approval_dimensions':['batch_acceptance','source_confirmation','calculation_authorization','gate5','gate6'],
        'SoF_exports':['JSON','HTML','UTF-8 CSV'],
        'default':'structured_SR_tables', 'agent_assisted_basic':['pairwise_binary_RR_OR_RD','pairwise_continuous_MD_SMD'],
        'execution_requires':['PI-approved plan','available named package','verified extraction','method validation','session provenance'],
        'external_handoff':['NMA','IPD','DTA_models','meta_regression','multivariate','complex_dependence','specialized_sparse_events']})
    write(root/'ma-handoff.json', {'schema_version':'1.0','status':'not_requested','requested_method':'',
        'data_inventory':[], 'effect_measures':[], 'unresolved_issues':[], 'execution_suggestions':[],
        'PI_decisions_needed':[], 'code_paths':[], 'result_paths':[], 'verification_status':'not_executed',
        'future_skill_interface':{'input':'this versioned handoff plus verified extraction','output':'versioned analysis, code, figures and provenance'}})

def install_catalog(root, cat, initial=False):
    root = Path(root)
    key = cat.get('guideline')
    if key not in read(root/'profile.json')['guidelines']: raise ValueError('catalog not selected')
    if not cat.get('version') or not cat.get('official_url','').startswith('https://'): raise ValueError('catalog provenance missing')
    items = cat.get('items', [])
    ids = [i.get('id') for i in items]
    if len(set(ids)) != len(ids) or any(not i or not x.get('label') for i,x in zip(ids,items)):
        raise ValueError('duplicate/empty catalog items')
    lock = read(root/'catalog-lock.json')
    if not initial:
        old = root/'catalogs'/f'{key}.json'
        if old.exists() and read(old).get('items'): raise ValueError('populated catalog immutable; create a revised sidecar')
        if not items or not cat.get('verified_by') or not cat.get('verified_at'): raise ValueError('import needs source-checked items, reviewer and date')
    dest = root/'catalogs'/f'{key}.json'
    dest.parent.mkdir(exist_ok=True)
    write(dest, cat)
    lock['catalogs'][key] = {'sha256':digest(dest), 'version':cat['version'], 'item_ids':ids}
    write(root/'catalog-lock.json', lock)
    rows, reqs = read(root/'checklist.json'), read(root/'requirements.json')
    for item in items:
        stages, hint = collection_hint(key,item['id'])
        rows.append({'guideline':key,'version':cat['version'],'item_id':item['id'],'label':item['label'],
            'status':'pending','evidence':[],'manuscript_locations':[], 'na_reason':'',
            'human_verified_by':'','human_verified_at':'','notes':''})
        reqs.append({'guideline':key,'item_id':item['id'],'collect_from_stages':stages,
            'artifact_hint':hint,'collection_status':'not_checked','missing_information':''})
    write(root/'checklist.json', rows)
    write(root/'requirements.json', reqs)

def anchor_errors(root, anchor, manuscript=False):
    errors=[]
    for key in ['path','sha256','location'] + (['document_version'] if manuscript else []):
        if not anchor.get(key): errors.append('anchor missing '+key)
    p = root/anchor.get('path','')
    if not p.is_file(): errors.append('anchor file missing')
    elif digest(p) != anchor.get('sha256'): errors.append('stale anchor hash')
    return errors

def audit(root):
    root=Path(root); p=read(root/'profile.json'); lock=read(root/'catalog-lock.json')
    rows=read(root/'checklist.json'); errors=[]; gaps=[]; expected=set()
    if p.get('selection_status') != 'confirmed' or not p.get('confirmed_by') or not p.get('confirmed_at'):
        errors.append('profile needs named PI confirmation and date')
    recommended=select(p['review_type'],p['target'],p['synthesis'],p.get('ipd'),p.get('harms'))
    if p['guidelines'] != recommended or p.get('main_guideline') != recommended[0]:
        errors.append('profile selection differs from supported selection; use explicit custom revision')
    for key in p['guidelines']:
        c=root/'catalogs'/f'{key}.json'; meta=lock['catalogs'].get(key,{})
        if not c.is_file() or digest(c)!=meta.get('sha256'):
            errors.append('catalog lock mismatch: '+key); continue
        cat=read(c)
        if not cat['items']: errors.append('catalog import required: '+key)
        if cat['version'] != meta.get('version'): errors.append('catalog version mismatch: '+key)
        expected.update((key,cat['version'],i['id']) for i in cat['items'])
    actual=[(r.get('guideline'),r.get('version'),r.get('item_id')) for r in rows]
    if len(set(actual))!=len(actual) or set(actual)!=expected: errors.append('checklist item set/version mismatch')
    for r in rows:
        label=r['guideline']+':'+r['item_id']; state=r.get('status')
        if state not in STATES: errors.append(label+': invalid status')
        if state in {'partial','missing','pending'}: gaps.append(label+': '+state)
        if state in {'reported','not_applicable'}:
            if not r.get('human_verified_by') or not r.get('human_verified_at'): errors.append(label+': human verification required')
        if state=='not_applicable' and not r.get('na_reason'): errors.append(label+': N/A reason required')
        if state=='reported' and (not r.get('evidence') or not r.get('manuscript_locations')):
            errors.append(label+': source evidence and manuscript location required')
        for a in r.get('evidence',[]): errors.extend(label+': '+x for x in anchor_errors(root,a))
        for a in r.get('manuscript_locations',[]): errors.extend(label+': '+x for x in anchor_errors(root,a,True))
    return {'structural_pass':not errors,'reporting_complete':not errors and not gaps,
            'errors':errors,'gaps':gaps,'items':len(rows),
            'scope':'structural checks plus recorded human sign-off; not independent semantic compliance'}

def safe(v):
    s=json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else str(v)
    return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s

def export(root, out, require_complete=False):
    root=Path(root); out=Path(out); result=audit(root)
    if out.exists() and any(out.iterdir()):
        raise ValueError('export directory must be new/empty to preserve prior export provenance')
    out.mkdir(parents=True,exist_ok=True)
    write(out/'audit.json',result)
    if require_complete and not result['reporting_complete']: raise ValueError('reporting incomplete; audit saved')
    rows=read(root/'checklist.json')
    fields=['guideline','version','item_id','label','status','evidence','manuscript_locations','na_reason','human_verified_by','human_verified_at','notes']
    for key in ['combined']+read(root/'profile.json')['guidelines']:
        with (out/(key+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
            for r in rows:
                if key=='combined' or r['guideline']==key: w.writerow({k:safe(r.get(k,'')) for k in fields})
    write(out/'gaps.json',{'errors':result['errors'],'unreported_items':result['gaps']})
    files={p.name:digest(p) for p in out.iterdir() if p.is_file() and p.name!='export-manifest.json'}
    write(out/'export-manifest.json',{'created_at':datetime.now(timezone.utc).isoformat(),
        'profile_sha256':digest(root/'profile.json'),'catalog_lock_sha256':digest(root/'catalog-lock.json'),
        'checklist_sha256':digest(root/'checklist.json'),'reporting_complete':result['reporting_complete'],'files':files})
    return result

def audit_statistics(rows, base):
    errors=[]; flags=[]; seen=set(); groups={}
    required=['extraction_id','study_id','report_id','outcome_id','original_measure_label','effect_measure',
        'value_origin','scale','adjusted','reference_group','treatment_group','event_definition',
        'favorable_direction','analysis_population','time_window','unit','missingness',
        'source','verification_status','reviewer','caveats']
    for r in rows:
        ident=r.get('extraction_id','?')
        if ident in seen: errors.append(ident+': duplicate extraction ID')
        seen.add(ident)
        for k in required:
            if k not in r or r[k] is None or (isinstance(r[k],str) and not r[k].strip()): errors.append(ident+': missing '+k)
        measure=r.get('effect_measure')
        if measure not in MEASURES: errors.append(ident+': invalid measure')
        label=str(r.get('original_measure_label','')).lower().strip()
        known={'odds ratio':'OR','risk ratio':'RR','relative risk':'RR','hazard ratio':'HR',
               'risk difference':'RD','mean difference':'MD','standardized mean difference':'SMD'}
        label_measure=known.get(label) or (label.upper() if label.upper() in MEASURES else None)
        if label_measure and label_measure!=measure: errors.append(ident+': original label conflicts with normalized measure')
        if measure in {'unclear','other'}: flags.append(ident+': measure needs source review')
        if r.get('adjusted') not in {True,False,'unclear','not_applicable'}: errors.append(ident+': invalid adjustment status')
        if r.get('adjusted') is True and not r.get('adjustment_variables'): flags.append(ident+': covariates missing')
        if r.get('scale') not in {'ratio','log','original','unclear'}: errors.append(ident+': invalid scale')
        if r.get('scale')=='unclear': flags.append(ident+': scale unresolved')
        if measure in {'OR','RR','HR'} and r.get('scale') not in {'ratio','log','unclear'}:
            errors.append(ident+': ratio measure requires ratio or log scale')
        if measure in {'RD','MD','SMD'} and r.get('scale') not in {'original','unclear'}:
            errors.append(ident+': difference measure requires original scale')
        if r.get('value_origin') not in {'reported','calculated','digitized','author_supplied'}: errors.append(ident+': invalid value origin')
        if r.get('value_origin') in {'calculated','digitized'} and not (r.get('parent_ids') and r.get('formula') and r.get('inputs')):
            errors.append(ident+': derivation provenance missing')
        estimate=r.get('estimate'); lo=r.get('ci_lower'); hi=r.get('ci_upper')
        for name,val in [('estimate',estimate),('ci_lower',lo),('ci_upper',hi)]:
            if val is not None and (isinstance(val,bool) or not isinstance(val,(int,float)) or not math.isfinite(val)):
                errors.append(ident+': nonfinite/nonnumeric '+name)
        numeric=lambda v: isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
        if not numeric(estimate): flags.append(ident+': effect estimate unavailable')
        if numeric(lo) and numeric(hi):
            if lo>hi or (numeric(estimate) and not lo<=estimate<=hi): errors.append(ident+': inconsistent CI')
            level=r.get('ci_level')
            if not numeric(level) or not 0<level<1: errors.append(ident+': CI level must be proportion')
        elif lo is not None or hi is not None: errors.append(ident+': incomplete CI')
        else: flags.append(ident+': CI unavailable')
        if measure in {'OR','RR','HR'} and r.get('scale')=='ratio':
            if any(numeric(v) and v<=0 for v in [estimate,lo,hi]): errors.append(ident+': ratio must be positive')
        for arm in ['treatment','control']:
            e,n=r.get(arm+'_events'),r.get(arm+'_total')
            if e is not None or n is not None:
                if not all(isinstance(v,int) and not isinstance(v,bool) for v in [e,n]) or not 0<=e<=n or n<=0: errors.append(ident+': invalid '+arm+' denominator')
                elif e==0 or e==n: flags.append(ident+': sparse/extreme '+arm+' cell')
        source=r.get('source',{})
        errors.extend(ident+': '+x for x in anchor_errors(Path(base),source))
        if not source.get('quote'): errors.append(ident+': source quote required')
        if r.get('analysis_ready'):
            if r.get('verification_status') not in {'human_verified','human_corrected'} or not r.get('reviewer') or not r.get('verified_at'):
                errors.append(ident+': analysis-ready requires dated human verification')
            if measure in {'unclear','other'} or r.get('scale')=='unclear' or r.get('adjusted')=='unclear': errors.append(ident+': unresolved statistic cannot be analysis-ready')
        else: flags.append(ident+': not analysis-ready')
        if r.get('dependence_group'): flags.append(ident+': dependence/shared-control handling required')
        for k in ['dispersion_type','design_caveat','rate_or_risk','endpoint_or_change','model_reported']:
            if r.get(k): flags.append(ident+': review '+k+' = '+str(r[k]))
        key=(r.get('outcome_id'),r.get('estimand','unspecified'))
        signature=(measure,r.get('scale'),str(r.get('adjusted')),r.get('time_window'),r.get('unit'))
        groups.setdefault(key,set()).add(signature)
    for key, values in groups.items():
        if len(values)>1: flags.append(str(key)+': mixed measure/scale/adjustment/time/unit; review poolability')
    return {'structural_pass':not errors,'errors':errors,'attention_flags':flags,'rows':len(rows),
        'pooling_approved':False,'semantic_source_verification':'requires human reviewer'}

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    q=sub.add_parser('init'); q.add_argument('directory'); q.add_argument('--review-type',choices=['intervention','diagnostic','scoping','other'],default='intervention'); q.add_argument('--target',choices=['final','protocol'],default='final'); q.add_argument('--synthesis',choices=['none','pairwise','network'],default='none'); q.add_argument('--ipd',action='store_true'); q.add_argument('--harms',action='store_true')
    q=sub.add_parser('audit'); q.add_argument('directory'); q.add_argument('--require-complete',action='store_true')
    q=sub.add_parser('export'); q.add_argument('directory'); q.add_argument('output'); q.add_argument('--require-complete',action='store_true')
    q=sub.add_parser('import-catalog'); q.add_argument('directory'); q.add_argument('catalog')
    q=sub.add_parser('audit-statistics'); q.add_argument('jsonl'); q.add_argument('--base',default='.'); q.add_argument('--output',required=True)
    q=sub.add_parser('plan'); q.add_argument('directory'); q.add_argument('--method',required=True)
    a=p.parse_args()
    try:
        if a.command=='init':
            if a.review_type=='other': raise ValueError('other review type requires a custom PI-confirmed profile; no automatic default')
            init(a.directory,a.review_type,a.target,a.synthesis,a.ipd,a.harms); return 0
        if a.command=='import-catalog': install_catalog(Path(a.directory),read(a.catalog)); return 0
        if a.command=='plan':
            root=Path(a.directory); h=read(root/'ma-handoff.json'); h['requested_method']=a.method
            h['status']='basic_plan_requires_PI' if a.method in {'RR','OR','RD','MD','SMD'} else 'external_method_handoff'
            h['execution_suggestions']=['Verify original measures and source scales; obtain PI analysis plan.',
                'Use available named package and independently validate outputs.' if h['status']=='basic_plan_requires_PI' else 'Prepare verified long-form data and unresolved issues for researcher or a future statistical skill.']
            write(root/'ma-handoff.json',h); print(json.dumps(h)); return 0
        if a.command=='audit-statistics':
            rows=[json.loads(x) for x in Path(a.jsonl).read_text().splitlines() if x.strip()]
            result=audit_statistics(rows,a.base); write(a.output,result)
        elif a.command=='audit': result=audit(a.directory)
        else: result=export(a.directory,a.output,a.require_complete)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0 if result['structural_pass'] and (not getattr(a,'require_complete',False) or result.get('reporting_complete')) else 1
    except (ValueError,KeyError,TypeError,OSError,json.JSONDecodeError) as exc:
        p.exit(2,str(exc)+'\n')

if __name__=='__main__': raise SystemExit(main())
