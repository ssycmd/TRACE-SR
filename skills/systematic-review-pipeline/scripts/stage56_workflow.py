#!/usr/bin/env python3
"""Versioned Stage5-6 controller. Source understanding remains with reviewers/LLM."""
import argparse, copy, csv, hashlib, html, importlib.util, json, math, os, re, shutil, subprocess, sys, uuid
from datetime import datetime, timezone
from pathlib import Path

HERE=Path(__file__).resolve().parent
ORDER=['extraction','appraisal','analysis_plan','analysis_dataset','analysis','additional_methods','grade','summary_of_findings','checklist']
KINDS={'extraction','provenance','appraisal','analysis_plan','analysis_input','grade','reporting','handoff','effects','prisma','manuscript','source_package'}
DECISIONS={'batch_acceptance','source_confirmation','calculation_authorization','additional_methods','gate5','gate6'}
DOMAINS={'risk_of_bias','inconsistency','indirectness','imprecision','publication_bias'}

def now(): return datetime.now(timezone.utc).isoformat()
def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,d):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+'.tmp'); tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8'); tmp.replace(p)
def lines(p): return [json.loads(s) for s in Path(p).read_text(encoding='utf-8').splitlines() if s.strip()]
def jsonl(p,rows): Path(p).write_text(''.join(json.dumps(x,ensure_ascii=False,allow_nan=False)+'\n' for x in rows),encoding='utf-8')
def sha(p):
    p=Path(p)
    if p.is_dir():
        return hashlib.sha256(json.dumps({x.relative_to(p).as_posix():sha(x) for x in sorted(p.rglob('*')) if x.is_file() and '__pycache__' not in x.parts},sort_keys=True).encode()).hexdigest()
    return hashlib.sha256(p.read_bytes()).hexdigest()
def loadmod(name):
    spec=importlib.util.spec_from_file_location('stage56_'+name,HERE/(name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def nonempty(v): return isinstance(v,str) and bool(v.strip())
def finite(v): return type(v) in {int,float} and math.isfinite(v)
def refuse(msg): raise ValueError(msg)

def init(root,mode='production',upstream_manifest=None):
    root=Path(root).resolve()
    if root.exists() and any(root.iterdir()): refuse('new Stage5-6 sidecar directory required; never initialize over an upstream project')
    if mode not in {'production','review','simulation'}: refuse('invalid workflow mode')
    root.mkdir(parents=True,exist_ok=True)
    snapshot={}
    if upstream_manifest:
        for f,h in read(upstream_manifest).items():
            p=Path(f).resolve()
            if not p.is_file() or sha(p)!=h: refuse('upstream manifest is stale: '+f)
            snapshot[str(p)]=h
    s={'workflow_version':'1.8.0','mode':mode,'created_at':now(),'review_mode':'batch_default_guided_on_request','order':ORDER,'artifacts':{},'decisions':[],'runs':{},'no_analyses':{},'no_analysis':None,'dataset':None,'sof':None,'export':None,'gate5':None,'gate6':None,'upstream_snapshot':snapshot}
    write(root/'stage56-state.json',s);(root/'events.jsonl').write_text('');save(root,s);return s

def current(root): return read(Path(root)/'stage56-state.json')
def event(root,kind,payload):
    p=Path(root)/'events.jsonl'
    with p.open('a',encoding='utf-8') as f:f.write(json.dumps({'event_id':uuid.uuid4().hex,'at':now(),'kind':kind,'payload':payload},ensure_ascii=False)+'\n')
def latest(s,kind):
    vals=[(i,a) for i,a in s['artifacts'].items() if a['kind']==kind]
    return vals[-1] if vals else (None,None)
def artifact(s,ident):
    if ident not in s['artifacts']: refuse('unknown artifact: '+str(ident))
    a=s['artifacts'][ident]
    if not Path(a['path']).exists() or sha(a['path'])!=a['sha256']: refuse('registered artifact changed; register a new immutable revision: '+ident)
    return a

def check_fresh(s):
    errors=[]
    for i in s['artifacts']:
        try:artifact(s,i)
        except (ValueError,OSError) as e:errors.append(str(e))
    for f,h in s['upstream_snapshot'].items():
        if not Path(f).is_file() or sha(f)!=h:errors.append('protected upstream changed: '+f)
    _,sp=latest(s,'source_package')
    if sp:
        try:
            r=source_package_review(s)
            if not r['passed']:errors.append('source package stale/incomplete: '+json.dumps(r['errors']))
        except (ValueError,OSError,KeyError,TypeError) as e:errors.append('source package error: '+str(e))
    for i,x in s['runs'].items():
        for f,h in x.get('files',{}).items():
            if not Path(f).is_file() or sha(f)!=h:errors.append('analysis output changed: '+i+':'+f)
    datasets=[s.get('dataset')]+[run.get('dataset') for run in s['runs'].values()]
    for ds in [x for x in datasets if x]:
        for f,h in ds.get('files',{}).items():
            if not Path(f).is_file() or sha(f)!=h:errors.append('materialized dataset changed: '+f)
        ap=Path(ds.get('source_audit',''))
        if ap.is_file():
            for f,h in read(ap).get('source_files',{}).items():
                if not Path(f).is_file() or sha(f)!=h:errors.append('audited publication changed: '+f)
    for key in ['sof','export'] + (['advanced_handoff'] if s.get('advanced_handoff') else []):
        x=s.get(key)
        if x:
            for f,h in x.get('files',{}).items():
                if not Path(f).is_file() or sha(f)!=h:errors.append(key+' output changed: '+f)
    gate=s.get('gate5')
    if gate and gate.get('snapshot_path'):
        mp=Path(gate['snapshot_path'])/'manifest.json'
        if not mp.is_file() or sha(mp)!=gate.get('snapshot_sha256'):errors.append('Gate5 preservation manifest changed')
    return errors

def accepted(s,ident):
    if not ident:return False
    return any(d['kind']=='batch_acceptance' and d.get('artifact_hashes',{}).get(ident)==s['artifacts'][ident]['sha256'] for d in s['decisions'])
def calculation_permission(s,plan_id):
    return next((d for d in reversed(s['decisions']) if d['kind']=='calculation_authorization' and d.get('artifact_hashes',{}).get(plan_id)==s['artifacts'][plan_id]['sha256']),None)
def confirmations(s):
    ans={}
    pid,p=latest(s,'provenance')
    if not p:return ans
    for d in s['decisions']:
        if d['kind']=='source_confirmation' and d.get('provenance_id')==pid and d.get('provenance_sha256')==p['sha256']:
            for i in d['cell_ids']:ans[i]=d
    return ans

def appraise_check(obj):
    ps=obj.get('profiles',[]) if isinstance(obj,dict) else obj
    if not isinstance(ps,list) or not ps:refuse('appraisal profiles must be nonempty')
    seen=set()
    for p in ps:
        if not isinstance(p,dict):refuse('appraisal profile must be an object')
        if not all(nonempty(p.get(k)) for k in ['profile_id','study_id','outcome_id','time_window','population','tool']):refuse('appraisal requires exact study/outcome/population/time/tool scope')
        if p['profile_id'] in seen:refuse('duplicate appraisal profile')
        seen.add(p['profile_id'])
        ds=p.get('domains',[])
        if p['tool']=='RoB2':
            variant=p.get('tool_variant')
            qs=p.get('signalling_questions',[])
            if not p.get('tool_version') or not variant or not qs:refuse('RoB2 version, variant and signalling-question answers required; five labels alone are not a completed appraisal')
            expected={'1.1','1.2','1.3','2.1','2.2','2.3','2.4','2.5','2.6','2.7','3.1','3.2','3.3','3.4','4.1','4.2','4.3','4.4','4.5','5.1','5.2','5.3'}
            if len({q.get('id') for q in qs})!=len(qs):refuse('duplicate signalling question')
            if variant=='parallel_assignment' and {q.get('id') for q in qs}!=expected:refuse('parallel-assignment RoB2 requires all22 operational question IDs')
            if variant!='parallel_assignment' and not p.get('variant_description'):refuse('other appraisal variants require an explicit description/reference')
            if any(q.get('answer') not in {'Y','PY','N','PN','NI','NA'} or not q.get('rationale') for q in qs):refuse('signalling answers and concise rationales required')
        if p['tool']=='RoB2' and {x.get('domain') for x in ds}!={'D1','D2','D3','D4','D5'}:refuse('RoB2 requires five domains')
        for x in ds:
            if not nonempty(x.get('rationale')) or x.get('judgment') not in ({'low risk','some concerns','high risk','not_assessable'} if p['tool']=='RoB2' else {'low risk','moderate risk','serious risk','critical risk','no information','not_assessable'}):refuse('invalid domain judgment/rationale')
            if not x.get('sources'):refuse('domain source anchors or explicit checked-source records required')
            for src in x['sources']:
                if not src.get('path') or not Path(src['path']).is_file() or sha(src['path'])!=src.get('sha256') or not src.get('location'):refuse('appraisal source anchor stale or incomplete')
        if p.get('overall') not in ({'low risk','some concerns','high risk','not_assessable'} if p['tool']=='RoB2' else {'low risk','moderate risk','serious risk','critical risk','no information','not_assessable'}):refuse('overall appraisal required')
    return ps

def active_plans(s):
    out={}
    for i,a in s['artifacts'].items():
        if a['kind']=='analysis_plan':
            p=read(a['path']);out[p.get('analysis_id','SR_only')]=i
    return out

def plan_done(s,i):
    return i in s.get('no_analyses',{}) or any(x['dataset']['plan_id']==i for x in s['runs'].values())

def invalidate_analysis_scope(s,analysis_id):
    s['runs']={i:x for i,x in s['runs'].items() if read(x['dataset']['plan']).get('analysis_id','SR_only')!=analysis_id}
    s['no_analyses']={i:x for i,x in s.get('no_analyses',{}).items() if read(s['artifacts'][i]['path']).get('analysis_id','SR_only')!=analysis_id}

def method_bindings(s):
    ids=list(active_plans(s).values())+[latest(s,k)[0] for k in ['extraction','provenance','appraisal','analysis_input','source_package']]
    return {i:artifact(s,i)['sha256'] for i in ids if i}

def method_choice(s):
    try:bindings=method_bindings(s)
    except (ValueError,OSError):return None
    for d in reversed(s['decisions']):
        if d['kind']=='additional_methods' and d.get('artifact_hashes')==bindings:
            return d
    return None

def method_status(s):
    d=method_choice(s)
    return {'question':'Do you want NMA or another MA method? Choose no, handoff, or deferred.',
            'status':d['choice'] if d else 'awaiting_PI_response',
            'methods':d.get('methods',[]) if d else [],
            'basic_analysis_may_continue':True,
            'advanced_analysis_executed':False,
            'grade_scope':'Current available evidence and completed analyses only; external analysis remains pending.'}

def choose_methods(root,d):
    s=current(root)
    if check_fresh(s):refuse('; '.join(check_fresh(s)))
    if not active_plans(s):refuse('register analysis plan before additional-method decision')
    if d.get('choice') not in {'no','handoff','deferred'}:refuse('additional-method choice must be no, handoff or deferred')
    methods=d.get('methods',[])
    if not isinstance(methods,list) or any(not nonempty(m) for m in methods):refuse('methods must be a list of nonempty names')
    if d['choice']=='handoff' and not methods:refuse('requested methods required for handoff')
    if d['choice']!='handoff' and methods:refuse('methods only allowed for a requested handoff')
    if d['choice']=='deferred' and not nonempty(d.get('defer_reason')):refuse('explicit deferral reason required; silence is not a decline')
    d['artifact_hashes']=method_bindings(s)
    d['decision_id']=uuid.uuid4().hex
    hand=None
    if d['choice']=='handoff':
        dest=Path(root)/'advanced-handoff'/d['decision_id']
        hand=loadmod('advanced_analysis_handoff').generate(s,d,dest)
    s['decisions'].append(d);s['advanced_handoff']=hand
    s['sof']=None;s['export']=None;s['gate5']=None;s['gate6']=None
    event(root,'additional_methods_decision',d);save(root,s);return {'decision':d,'handoff':hand}

def register(root,ident,kind,path,source_root=None):
    s=current(root);root=Path(root).resolve();path=Path(path).resolve()
    if kind not in KINDS or not isinstance(ident,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}',ident) or ident in s['artifacts']:refuse('invalid kind or reused artifact ID; use a new revision ID')
    if not path.exists() or path==root or (path.is_dir() and root.is_relative_to(path)):refuse('artifact missing or encloses controller sidecar')
    if kind=='appraisal':appraise_check(read(path))
    s['artifacts'][ident]={'kind':kind,'path':str(path),'sha256':sha(path),'registered_at':now(),'source_root':str(Path(source_root).resolve()) if source_root else str(path.parent)}
    # New scientific inputs invalidate downstream results, never retroactively bless old outputs.
    if kind in {'extraction','provenance','appraisal','source_package'}:
        s['dataset']=None;s['no_analysis']=None;s['no_analyses']={};s['runs']={};s['sof']=None;s['export']=None;s['gate5']=None;s['gate6']=None
    elif kind in {'analysis_plan','analysis_input'}:
        pi,pa=latest(s,'analysis_plan')
        if pa:invalidate_analysis_scope(s,read(pa['path']).get('analysis_id','SR_only'))
        s['dataset']=None;s['no_analysis']=None;s['sof']=None;s['export']=None;s['gate5']=None;s['gate6']=None
    elif kind=='grade':s['sof']=None;s['export']=None;s['gate5']=None;s['gate6']=None
    elif kind in {'handoff','effects'}:
        if kind=='effects':s['sof']=None
        s['export']=None;s['gate5']=None;s['gate6']=None
    elif kind in {'reporting','manuscript','prisma'}:s['export']=None;s['gate6']=None
    if kind in {'extraction','provenance','appraisal','analysis_plan','analysis_input','source_package'}:s['advanced_handoff']=None
    event(root,'register',{'id':ident,**s['artifacts'][ident]});save(root,s);return s['artifacts'][ident]

def decide(root,d):
    s=current(root);d=copy.deepcopy(d)
    if d.get('kind') not in DECISIONS or not all(nonempty(d.get(k)) for k in ['reviewer','statement','at']):refuse('explicit typed decision, reviewer, timestamp and statement required')
    try:datetime.fromisoformat(d['at'].replace('Z','+00:00'))
    except (ValueError,TypeError):refuse('decision timestamp must be an explicit ISO date or timestamp')
    if check_fresh(s):refuse('; '.join(check_fresh(s)))
    if d['kind']=='batch_acceptance':
        if d.get('attests_values') or d.get('attests_quotes') or d.get('calculation_permission'):refuse('batch acceptance cannot imply source confirmation or permission to calculate')
        ids=d.get('artifact_ids',[])
        if not isinstance(ids,list) or not ids or not all(isinstance(i,str) for i in ids) or len(set(ids))!=len(ids):refuse('nonempty unique artifact IDs required')
        d['artifact_hashes']={i:artifact(s,i)['sha256'] for i in ids}
    elif d['kind']=='source_confirmation':
        if d.get('attests_values') is not True or d.get('attests_quotes') is not True:refuse('source confirmation must explicitly attest actual value and quote checks, not accepting an AI proposal')
        i,a=latest(s,'provenance')
        if not a:refuse('register numeric provenance first')
        ids={x['extraction_id'] for x in lines(a['path'])}
        if not isinstance(d.get('cell_ids'),list) or not d.get('cell_ids') or not all(isinstance(i,str) for i in d['cell_ids']) or len(set(d['cell_ids']))!=len(d['cell_ids']) or not set(d['cell_ids'])<=ids:refuse('source confirmation cell set invalid')
        d.update(provenance_id=i,provenance_sha256=a['sha256'])
        s['dataset']=None;s['sof']=None;s['export']=None;s['gate5']=None;s['gate6']=None
    elif d['kind']=='calculation_authorization':
        if d.get('calculation_permission') is not True:refuse('explicit calculation permission required')
        i=d.get('analysis_plan_id');a=artifact(s,i)
        if a['kind']!='analysis_plan':refuse('calculation permission must bind an analysis plan')
        d['artifact_hashes']={i:a['sha256']}
    elif d['kind']=='additional_methods':
        return choose_methods(root,d)
    elif d['kind']=='gate5':
        pre=preflight(root,s)
        if s['mode']=='production' and not pre['formal_gate5_ready']:refuse('Gate5 blocked: '+'; '.join(pre['blockers']))
        if s['mode']=='review' and not pre['workflow_ready']:refuse('review Gate5 needs a complete bounded workflow')
        s['gate5']={'approved_at':d['at'],'approved_by':d['reviewer'],'status':'approved' if s['mode']=='production' else s['mode']+'_approved','formal_stage5_freeze':s['mode']=='production','formal_quantitative_freeze':s['mode']=='production' and bool(s['runs']),'scope_note':d['statement']}
    elif d['kind']=='gate6':
        if not s.get('gate5') or not s.get('export'):refuse('Gate5 and reporting export required')
        if s['mode']=='production' and not s['export'].get('reporting_complete'):refuse('reporting gaps or missing validated PRISMA prevent formal Gate6 closure')
        s['gate6']={'status':'PI_accepted_local_delivery' if s['mode']=='production' else s['mode']+'_delivery_accepted','approved_by':d['reviewer'],'at':d['at'],'external_receipt':'not_claimed'}
    d['decision_id']=uuid.uuid4().hex;s['decisions'].append(d);event(root,'decision',d);save(root,s);return d

def milestones(s):
    e,_=latest(s,'extraction');ap,_=latest(s,'appraisal');pl,_=latest(s,'analysis_plan');gr,_=latest(s,'grade')
    raw=[bool(e and accepted(s,e)),bool(ap and accepted(s,ap)),bool(pl and accepted(s,pl)),bool(s.get('dataset') or s.get('no_analysis')),bool(pl and plan_done(s,pl)),bool(method_choice(s)),bool(gr and accepted(s,gr)),bool(s.get('sof')),bool(s.get('export'))]
    done={};prev=True
    for k,v in zip(ORDER,raw):done[k]=bool(prev and v);prev=done[k]
    return done

def save(root,s):
    errors=check_fresh(s);ms=milestones(s)
    conf=confirmations(s)
    s['additional_methods']=method_status(s)
    s['status']={'milestones':ms,'next_action':next((k for k,v in ms.items() if not v),'PI_Gate6_delivery_review'),'batch_accepted_artifact_ids':sorted({i for d in s['decisions'] if d['kind']=='batch_acceptance' for i in d.get('artifact_hashes',{})}),'source_verified_cell_ids':sorted(conf),'source_verified_cells':len(conf),'calculation_allowed':any(calculation_permission(s,i) for i,a in s['artifacts'].items() if a['kind']=='analysis_plan'),'analysis_ready':bool(s.get('dataset',{}).get('formal_ready')) if s.get('dataset') else False,'formal_gate5_frozen':bool(s.get('gate5',{}).get('snapshot_path') and s['mode']=='production') if s.get('gate5') else False,'gate5_status':s['gate5']['status'] if s.get('gate5') else 'pending','gate6_status':s['gate6']['status'] if s.get('gate6') else 'pending','stale_errors':errors}
    s['status']['additional_methods']=s['additional_methods']
    s['status']['source_package']=source_package_review(s)
    if s.get('gate5') and not errors:
        s['status']['next_action']=('checklist' if not s.get('export') else 'PI_Gate6_delivery_review') if s['mode']=='simulation' or s['gate5'].get('snapshot_path') else 'snapshot_approved_Gate5'
    if errors:s['status']['analysis_ready']=False;s['status']['formal_gate5_frozen']=False;s['status']['next_action']='repair_stale_inputs_or_outputs'
    s['updated_at']=now();write(Path(root)/'stage56-state.json',s)

def source_package_review(s,required=None):
    i,a=latest(s,'source_package')
    if not a:return {'passed':False,'errors':[{'code':'SOURCE_PACKAGE_REQUIRED'}],'report_ids':[]}
    obj=read(a['path']);result=loadmod('audit_source_package').audit(obj,Path(a['path']).parent)
    needed=set(required or [])
    _,ha=latest(s,'handoff')
    if ha:needed.update(read(ha['path']).get('report_ids',[]))
    _,ea=latest(s,'extraction')
    if ea:
        e=read(ea['path']);ee=e if isinstance(e,list) else e.get('rows',[])
        needed.update(r['report_id'] for r in ee if r.get('report_id'))
    if not needed<=set(result['report_ids']):result['errors'].append({'code':'INCLUDED_REPORT_SUPPLEMENT_SCOPE_MISSING','detail':sorted(needed-set(result['report_ids']))})
    result['passed']=not result['errors'];return result

def require_source_package(s,required=None,calculation=False):
    r=source_package_review(s,required)
    if not r['passed']:refuse('publication/supplement package audit failed: '+json.dumps(r['errors']))
    if calculation:
        for ex in r['exceptions']:
            allowed={'production_calculation'} if s['mode']=='production' else {'review_calculation','production_calculation'}
            if ex['allowed_scope'] not in allowed:refuse('supplement exception does not authorize this calculation scope: '+ex['report_id'])
    return r

def prerequisites(s):
    for k in ['extraction','appraisal','analysis_plan']:
        i,a=latest(s,k)
        if not a or not accepted(s,i):refuse(k+' must be registered and batch accepted before dataset/analysis')
    if check_fresh(s):refuse('; '.join(check_fresh(s)))

def prepare_dataset(root):
    root=Path(root);s=current(root);prerequisites(s)
    pid,pa=latest(s,'provenance');iid,ia=latest(s,'analysis_input');plid,pla=latest(s,'analysis_plan')
    if not pa or not ia:refuse('numeric provenance and exact analysis input required')
    permission=calculation_permission(s,plid)
    if not permission:refuse('explicit calculation authorization is distinct from batch approval')
    pp=read(pla['path']);rs=lines(ia['path']);allps=lines(pa['path']);confirmed=confirmations(s)
    package=require_source_package(s,[x.get('report_id') for x in rs if x.get('report_id')],calculation=True)
    for x in rs:
        source=str((Path(ia['source_root'])/x.get('source',{}).get('path','')).resolve())
        if package['document_files'].get(source,{}).get('report_id')!=x.get('report_id'):refuse('analysis source file is not linked to input report_id: '+str(x.get('report_id')))
    needed={i for x in rs for i in x.get('source_cell_ids',[])}
    if not needed or not needed<={x['extraction_id'] for x in allps}:refuse('explicit numeric source subset missing or unknown')
    ps=[x for x in allps if x['extraction_id'] in needed]
    numeric={x['extraction_id']:x for x in ps}
    for row in rs:
        for cid in row['source_cell_ids']:
            for key in ['text_check','table_check','authoritative_check']:
                ck=numeric[cid].get(key,{})
                if ck.get('source_role') in {'publication_main','publication_supplement','publication_correction'}:
                    path=str((Path(pa['source_root'])/ck.get('path','')).resolve())
                    if package['document_files'].get(path,{}).get('report_id')!=row.get('report_id'):refuse('numeric source belongs to another/unregistered report: '+cid)
    if not rs or not ps:refuse('empty dataset/provenance cannot become ready')
    folder=root/'audits'/('dataset-'+uuid.uuid4().hex);folder.mkdir(parents=True)
    for x in ps:
        if x['extraction_id'] in confirmed:
            d=confirmed[x['extraction_id']];x.update(analysis_ready=True,verification_status='human_verified',verified_by=d['reviewer'],verified_at=d['at'],confirmation_decision=d['decision_id'])
        else:
            x.update(analysis_ready=False)
            # Existing externally verified rows require explicit event import, not unbound ready flags.
            for k in ['verified_by','verified_at']:x.pop(k,None)
            x['verification_status']='pending_source_confirmation'
    source=folder/'numeric-provenance.jsonl';jsonl(source,ps)
    audit=loadmod('audit_extraction_provenance').audit(ps,Path(pa['source_root']))
    audit.update(input_path=str(source.resolve()),input_sha256=sha(source));write(folder/'source-audit.json',audit)
    if not audit['structural_pass']:refuse('source audit failed; details at '+str(folder/'source-audit.json'))
    pp.update(run_mode=s['mode'],PI_approval={'approved_by':permission['reviewer'],'approved_at':permission['at'],'statement':permission['statement'],'calculation_permission':True},provenance_audit={'path':str((folder/'source-audit.json').resolve()),'sha256':sha(folder/'source-audit.json')})
    material=[];extract=[]
    for x in rs:
        x=copy.deepcopy(x);ids=x.get('source_cell_ids',[]);verified=bool(ids) and all(i in confirmed for i in ids)
        x.update(data_mode=s['mode'],analysis_ready=verified and s['mode']=='production')
        if verified:
            ds=[confirmed[i] for i in ids];x.update(verification_status='human_verified',quote_verification='human_verified',verified_by='; '.join(sorted({d['reviewer'] for d in ds})),verified_at=max(d['at'] for d in ds))
        else:x.update(verification_status='pending_source_confirmation',quote_verification='pending')
        material.append(x)
        if not x.get('report_id') or not pp.get('time_origin'):refuse('exact input report_id and plan time_origin required')
        binary=pp.get('measure') in {'RR','OR','RD'}
        ce={'extraction_id':x['study_id']+'-'+pp['analysis_id'],'study_id':x['study_id'],'report_id':x['report_id'],'outcome_id':x['outcome_id'],'outcome_definition':pp.get('outcome_definition',x['outcome_id']),'time_origin':pp['time_origin'],'time_window':x['time_window'],'estimand':pp.get('estimand','unadjusted raw-arm endpoint contrast'),'data_type':'binary' if binary else 'continuous','analysis_population':x['analysis_population'],'unit':x['unit'],'source_document_sha256':x['source']['sha256'],'source_anchor':{'location_label':x['source']['location'],'excerpt':x['source']['quote'],'quote_verification':x['quote_verification']},'analysis_ready':x['analysis_ready'],'verification_status':x['verification_status']}
        for k in ['treatment_events','treatment_total','control_events','control_total']: 
            if k in x:ce[k]=x[k]
        if not binary:
            # Continuous raw cells are validated by pairwise runner; no fabricated reported effect estimate/CI.
            ce['analysis_ready']=False;ce['data_type']='raw_continuous_pending_effect_computation'
        extract.append(ce)
    inp=folder/'analysis-input.jsonl';jsonl(inp,material);write(folder/'analysis-plan.json',pp);ep=folder/'extraction-subset.jsonl';jsonl(ep,extract)
    ex=subprocess.run([sys.executable,str(HERE/'audit_extraction.py'),'--extraction',str(ep),'--out-dir',str(folder/'extraction-audit')],capture_output=True,text=True)
    write(folder/'extraction-command.json',{'returncode':ex.returncode,'stdout':ex.stdout,'stderr':ex.stderr})
    validation=loadmod('run_pairwise').validate(material,pp,Path(ia['source_root']));write(folder/'pairwise-input-audit.json',validation)
    if not validation['input_validation_pass']:refuse('pairwise input not ready; details at '+str(folder/'pairwise-input-audit.json'))
    integrity=read(folder/'extraction-audit/extraction_audit_summary.json')
    if ex.returncode:refuse('extraction subset invalid')
    s['dataset']={'folder':str(folder.resolve()),'input':str(inp.resolve()),'plan':str((folder/'analysis-plan.json').resolve()),'source_audit':str((folder/'source-audit.json').resolve()),'formal_ready':s['mode']=='production' and audit['analysis_ready_freeze_allowed'] and (integrity['analysis_ready_freeze_allowed'] or not pp['measure'] in {'OR','RR','RD'}),'plan_id':plid,'input_id':iid,'provenance_id':pid,'data_mode':s['mode'],'files':{str(x.resolve()):sha(x) for x in folder.rglob('*') if x.is_file()}}
    event(root,'dataset_prepared',s['dataset']);save(root,s);return s['dataset']

def run(root,rscript='Rscript'):
    root=Path(root);s=current(root);prerequisites(s)
    ds=prepare_dataset(root);s=current(root)
    if s['mode']=='production' and not ds['formal_ready']:refuse('formal dataset not ready')
    target=root/'analyses'/('run-'+uuid.uuid4().hex)
    code=loadmod('run_pairwise').execute(ds['input'],ds['plan'],target,Path(artifact(s,ds['input_id'])['source_root']),rscript)
    if code:refuse('analysis failed; code='+str(code)+'; logs='+str(target))
    result=read(target/'results.json');ident=target.name;s['runs'][ident]={'directory':str(target.resolve()),'result':result,'dataset':ds,'files':{str(x.resolve()):sha(x) for x in target.rglob('*') if x.is_file()}}
    s['no_analysis']=None;s.get('no_analyses',{}).pop(ds['plan_id'],None);s['sof']=None;s['export']=None;s['gate5']=None;s['gate6']=None;event(root,'analysis_completed',s['runs'][ident]);save(root,s);return {'run_id':ident,**s['runs'][ident]}

def no_analysis(root,reason,requested_method=''):
    s=current(root);prerequisites(s)
    if not nonempty(reason):refuse('explicit nonanalysis reason required')
    s['no_analysis']={'reason':reason,'requested_method':requested_method,'status':'not_performed','at':now(),'plan_id':latest(s,'analysis_plan')[0],'plan_sha256':latest(s,'analysis_plan')[1]['sha256'],'external_handoff':bool(requested_method),'suggestion':'Provide source-linked data, estimand, measure and unresolved issues to researcher; no advanced method automatically executed.'}
    invalidate_analysis_scope(s,read(latest(s,'analysis_plan')[1]['path']).get('analysis_id','SR_only'));s.setdefault('no_analyses',{})[latest(s,'analysis_plan')[0]]=s['no_analysis'];s['dataset']=None;s['sof']=None;s['export']=None;s['gate5']=None;s['gate6']=None;event(root,'analysis_not_performed',s['no_analysis']);save(root,s);return s['no_analysis']

def resolve_effect(s,p):
    src=p.get('effect_source',{});kind=src.get('kind')
    if kind=='narrative':
        a=artifact(s,src.get('artifact_id'))
        if not src.get('location') or not src.get('reason'):refuse('narrative GRADE requires evidence location and reason')
        return None
    if kind=='run':
        run=s['runs'].get(src.get('run_id'))
        if not run:refuse('GRADE refers to missing analysis run')
        plan=read(run['dataset']['plan']);inp=lines(run['dataset']['input'])
        for k in ['outcome_id','time_window','analysis_population']:
            if p.get(k)!=plan.get(k):refuse('GRADE evidence body differs from run '+k)
        if plan.get('clinical_population') and p.get('population')!=plan['clinical_population']:refuse('GRADE clinical population differs from approved plan')
        x=run['result']['result'];return {'measure':plan['measure'],'estimate':x['estimate'],'ci_lower':x['ci_lower'],'ci_upper':x['ci_upper'],'studies':len(inp),'participants':sum(x['treatment_total']+x['control_total'] for x in inp),'run_id':src['run_id']}
    if kind=='reported':
        a=artifact(s,src.get('artifact_id'));obj=read(a['path']);rs=obj.get('effects',[]) if isinstance(obj,dict) else obj;x=next((v for v in rs if v.get('effect_id')==src.get('effect_id')),None)
        if not x:refuse('reported effect missing')
        for k in ['outcome_id','time_window','analysis_population']:
            if x.get(k)!=p.get(k):refuse('GRADE differs from reported effect '+k)
        src=x.get('source',{})
        if not src.get('path') or not Path(src['path']).is_file() or sha(src['path'])!=src.get('sha256') or not src.get('quote') or not src.get('location'):refuse('reported effect source stale or incomplete')
        if x.get('original_measure')!=x.get('measure'):refuse('original reported effect measure cannot be relabeled')
        if x.get('measure') not in {'OR','RR','HR','RD','MD','SMD'} or not all(finite(x.get(k)) for k in ['estimate','ci_lower','ci_upper']) or not x['ci_lower']<=x['estimate']<=x['ci_upper']:refuse('reported effect/CI invalid')
        if x['measure'] in {'OR','RR','HR'} and x['ci_lower']<=0:refuse('nonpositive ratio')
        if s['mode']=='production' and (not x.get('source_cell_ids') or not all(i in confirmations(s) for i in x['source_cell_ids'])):refuse('reported numerical effects require source confirmations')
        if s['mode']=='production':
            _,pa=latest(s,'provenance');provs={v['extraction_id']:v for v in lines(pa['path'])};mapping=x.get('source_fields',{})
            for field in ['estimate','ci_lower','ci_upper']:
                v=provs.get(mapping.get(field),{})
                if mapping.get(field) not in x['source_cell_ids'] or v.get('selected_value')!=x[field] or v.get('population')!=x['analysis_population']:refuse('reported effect per-number source mapping invalid')
        return {k:x[k] for k in ['measure','estimate','ci_lower','ci_upper','studies','participants']}
    refuse('GRADE needs a traceable run, reported effect or narrative source')

def grade_rows(s):
    i,a=latest(s,'grade')
    if not a or not accepted(s,i):refuse('GRADE artifact requires explicit batch acceptance')
    obj=read(a['path']);ps=obj.get('profiles',[]) if isinstance(obj,dict) else obj
    if not ps:refuse('GRADE profiles empty')
    seen=set();out=[]
    for p in ps:
        if not isinstance(p,dict):refuse('GRADE profile must be an object')
        p=copy.deepcopy(p)
        if not all(nonempty(p.get(k)) for k in ['profile_id','outcome_id','population','time_window','analysis_population']):refuse('GRADE evidence-body identity incomplete')
        key=tuple(p[k] for k in ['outcome_id','population','time_window','analysis_population'])
        if key in seen:refuse('duplicate GRADE evidence body')
        seen.add(key)
        if p.get('status') not in {'assessed','not_assessable'}:refuse('invalid GRADE assessment status')
        if p.get('status')=='not_assessable':
            if not p.get('reason') or p.get('certainty') is not None:refuse('unassessable GRADE needs reason and no invented certainty')
            p['resolved_effect']=None;out.append(p);continue
        basis=p.get('imprecision_basis',{})
        if basis.get('timing') not in {'prespecified','post_hoc','not_defined'} or not basis.get('rationale'):refuse('GRADE requires explicit imprecision threshold timing and reasoning')
        ds=p.get('domains',{})
        if set(ds)!=DOMAINS:refuse('GRADE requires all five domains')
        if p.get('starting_certainty')!='high_RCT':refuse('this bounded module expects RCT GRADE starting point; other frameworks need handoff')
        for k,d in ds.items():
            if type(d.get('downgrade')) is not int or d['downgrade'] not in {0,1,2} or not nonempty(d.get('rationale')):refuse('explicit downgrade/rationale required, not automatic checklist scoring')
        level=max(0,3-sum(d['downgrade'] for d in ds.values()));expected=['very low','low','moderate','high'][level]
        if p.get('certainty')!=expected:refuse('certainty inconsistent with declared downgrade levels')
        ef=resolve_effect(s,p);p['resolved_effect']=ef
        if ef and p.get('baseline_risk') is not None:
            b=p['baseline_risk']
            if not finite(b) or not 0<=b<=1 or not p.get('baseline_risk_source'):refuse('absolute-risk illustration needs valid baseline and source')
            if ef['measure']!='RR':refuse('bounded absolute-risk conversion is RR only; do not treat HR/OR as RR')
            if ef['ci_upper']*b>1:refuse('absolute-risk upper bound exceeds1; no silent clipping')
            p['absolute_per1000']={'baseline':b*1000,'treatment':b*ef['estimate']*1000,'lower':b*ef['ci_lower']*1000,'upper':b*ef['ci_upper']*1000,'label':'reference-risk illustration, not pooled observed absolute risk'}
        out.append(p)
    return out

def sof(root):
    root=Path(root);s=current(root);prerequisites(s)
    if not all(plan_done(s,i) for i in active_plans(s).values()):refuse('execute or document nonanalysis for every active plan before final GRADE/SoF')
    if not method_choice(s):refuse('ask and record additional-method choice before final GRADE/SoF; basic analysis can proceed meanwhile')
    require_source_package(s)
    ps=grade_rows(s);dest=root/'reporting'/('sof-'+uuid.uuid4().hex);dest.mkdir(parents=True);write(dest/'summary-of-findings.json',{'mode':s['mode'],'profiles':ps,'not_automatic_clinical_grading':True,'additional_methods':method_status(s)})
    h=html.escape;body='<meta charset="utf-8"><title>Summary of findings</title><h1>Summary of findings - '+h(s['mode'])+'</h1><table border="1"><tr><th>Evidence body</th><th>Effect</th><th>Certainty</th><th>Rationale / gaps</th></tr>'
    for p in ps:body+='<tr><td>'+h(p['outcome_id']+' / '+p['population']+' / '+p['time_window'])+'</td><td>'+h(json.dumps(p.get('resolved_effect'),ensure_ascii=False))+'</td><td>'+h(str(p.get('certainty') or 'not assessed'))+'</td><td>'+h(json.dumps(p.get('domains') or p.get('reason'),ensure_ascii=False))+'</td></tr>'
    (dest/'summary-of-findings.html').write_text(body+'</table>',encoding='utf-8')
    with (dest/'summary-of-findings.csv').open('w',encoding='utf-8-sig',newline='') as f:
        cols=['profile_id','outcome_id','population','time_window','certainty','measure','estimate','ci_lower','ci_upper','studies','participants','status','reason'];cw=csv.DictWriter(f,fieldnames=cols);cw.writeheader()
        for p in ps:
            row={**{k:p.get(k,'') for k in cols},**(p.get('resolved_effect') or {})};row={k:row.get(k,'') for k in cols}
            cw.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for k,v in row.items()})
    s['sof']={'directory':str(dest.resolve()),'profiles':len(ps),'grade_id':latest(s,'grade')[0],'files':{str(x.resolve()):sha(x) for x in dest.iterdir() if x.is_file()}};s['export']=None;s['gate5']=None;s['gate6']=None;event(root,'SoF_exported',s['sof']);save(root,s);return s['sof']

def handoff_ready(s):
    i,a=latest(s,'handoff')
    if not a:return False
    x=read(a['path'])
    ok=bool(accepted(s,i) and x.get('status') in {'verified_final','PI_scoped_exception'} and x.get('reviewer') and x.get('at') and x.get('report_ids') and x.get('study_ids') and x.get('scope') and (x.get('status')!='PI_scoped_exception' or x.get('reason')))
    if not ok:return False
    reports=x['report_ids'];studies=x['study_ids'];links=x.get('report_study_links',{})
    if len(set(reports))!=len(reports) or len(set(studies))!=len(studies) or set(links)!=set(reports) or not set(links.values())<=set(studies):return False
    for run in s['runs'].values():
        for row in lines(run['dataset']['input']):
            if links.get(row.get('report_id'))!=row['study_id']:return False
    return True

def preflight(root,s=None):
    s=s or current(root);errors=check_fresh(s);ms=milestones(s);blockers=list(errors)
    # Checklist is Stage6 and not a Gate5 prerequisite.
    if not all(ms[k] for k in ORDER[:-1]):blockers.append('Stage5 milestones through SoF not complete')
    try:
        if ms['grade']:grade_rows(s)
    except (ValueError,OSError) as e:blockers.append(str(e))
    if not handoff_ready(s):blockers.append('verified or explicitly scoped PI Stage4handoff required')
    if not all(plan_done(s,i) for i in active_plans(s).values()):blockers.append('active analysis plans lack execution or documented nonanalysis')
    pkg=source_package_review(s)
    if not pkg['passed']:blockers.append('mandatory publication/supplement review incomplete: '+json.dumps(pkg['errors']))
    quant=bool(s['runs'])
    if quant and any(not x['dataset']['formal_ready'] or x['result']['run_mode']!='production' for x in s['runs'].values()):blockers.append('formal quantitative source/dataset verification incomplete')
    if not s['upstream_snapshot']:blockers.append('upstream protection snapshot required before formal Gate5freeze')
    return {'mode':s['mode'],'milestones':ms,'workflow_ready':not errors and pkg['passed'] and all(ms[k] for k in ORDER[:-1]),'formal_gate5_ready':not blockers,'blockers':blockers,'simulation_can_advance_without_claiming_verification':s['mode']=='simulation','upstream_unchanged':not any('upstream' in x for x in errors)}

def freeze(root):
    root=Path(root);s=current(root)
    if not s.get('gate5'):refuse('explicit Gate5 decision required; prior batch acceptance is not a gate decision')
    a=preflight(root,s)
    if check_fresh(s) or (s['mode']=='production' and not a['formal_gate5_ready']):refuse('Gate5preflight failed: '+'; '.join(a['blockers']))
    dest=root/'freezes'/('gate5-'+uuid.uuid4().hex);dest.mkdir(parents=True);write(dest/'manifest.json',{'mode':s['mode'],'formal_analysis_ready':s['mode']=='production' and bool(s.get('dataset') and s['dataset']['formal_ready']),'gate5':s['gate5'],'audit':a,'artifact_hashes':{i:x['sha256'] for i,x in s['artifacts'].items()},'run_manifests':s['runs'],'advanced_analysis_handoff':s.get('advanced_handoff'),'additional_methods':method_status(s),'decisions':s['decisions'],'created_at':now()});s['gate5']['snapshot_path']=str(dest.resolve());s['gate5']['snapshot_sha256']=sha(dest/'manifest.json');event(root,'Gate5_snapshot',str(dest));save(root,s);return str(dest)

def export(root):
    root=Path(root);s=current(root)
    if not s.get('gate5'):refuse('Gate5 approval or simulation transition required before Stage6 final export')
    if s['mode']!='simulation' and not s['gate5'].get('snapshot_path'):refuse('approved Gate5 must be snapshotted before Stage6 export')
    if check_fresh(s):refuse('; '.join(check_fresh(s)))
    rid,ra=latest(s,'reporting')
    if not ra or not Path(ra['path']).is_dir():refuse('registered reporting-toolkit sidecar directory required')
    out=root/'exports'/('stage6-'+uuid.uuid4().hex);out.mkdir(parents=True)
    result=loadmod('reporting_toolkit').export(ra['path'],out/'checklists',False)
    prisma_valid=False;prisma_detail='PRISMAcount state not supplied; no invented flow'
    pi,pa=latest(s,'prisma')
    if pa:
        counts=read(pa['path']);required={'review_title','databases_registers','other_methods','total_reports_included','total_studies_included'}
        missing=sorted(required-set(counts));count_errors=[]
        for name in ['databases_registers','other_methods']:
            block=counts.get(name,{})
            fields=['reports_sought','reports_not_retrieved','reports_assessed','reports_included','fulltext_exclusion_reasons']
            fields+=['database_records','register_records','duplicates_removed','automation_removed','other_removed_before_screening','records_screened','records_excluded'] if name=='databases_registers' else ['source_counts']
            for key in fields:
                if key not in block:missing.append(name+'.'+key);continue
                value=block[key]
                vals=list(value.values()) if isinstance(value,dict) else [value]
                if value is None or any(type(v) is not int or v<0 for v in vals):count_errors.append(name+'.'+key+' unknown/negative/nonnumeric')
        for key in ['total_reports_included','total_studies_included']:
            if type(counts.get(key)) is not int or counts[key]<0:count_errors.append(key+' unknown/negative/nonnumeric')
        if missing or count_errors:
            prisma_detail='Unknown/incomplete PRISMA counts retained; no final flow generated.'
            write(out/'prisma-execution.json',{'returncode':None,'validated_against_handoff':False,'missing_fields':missing,'count_errors':count_errors,'log':prisma_detail})
        else:
            p=subprocess.run([sys.executable,str(HERE/'build_prisma.py'),'--state',pa['path'],'--out-dir',str(out/'prisma')],capture_output=True,text=True)
            prisma_valid=p.returncode==0;prisma_detail=p.stdout+p.stderr
            hi,ha=latest(s,'handoff')
            if prisma_valid and ha:
                hand=read(ha['path'])
                if hand.get('status')!='verified_final' or counts.get('total_studies_included')!=len(set(hand.get('study_ids',[]))) or counts.get('total_reports_included')!=len(set(hand.get('report_ids',[]))):
                    prisma_valid=False;prisma_detail+='\nPRISMAfinal totals differ from verified full-text handoff or handoff is a scoped exception.'
            write(out/'prisma-execution.json',{'returncode':p.returncode,'validated_against_handoff':prisma_valid,'log':prisma_detail})
    for ident,a in s['artifacts'].items():
        if a['kind'] in {'extraction','appraisal','grade','manuscript','effects','handoff','source_package'} and Path(a['path']).is_file():
            target=out/'evidence'/(ident+Path(a['path']).suffix);target.parent.mkdir(exist_ok=True);shutil.copyfile(a['path'],target)
    for ident,run in s['runs'].items():shutil.copytree(run['directory'],out/'analysis'/ident)
    if s.get('sof'):shutil.copytree(s['sof']['directory'],out/'summary-of-findings')
    if s.get('advanced_handoff'):
        shutil.copytree(s['advanced_handoff']['directory'],out/'advanced-analysis-handoff')
    handoff={'source_package_audit':source_package_review(s),'additional_methods':method_status(s),'advanced_analysis_handoff':s.get('advanced_handoff'),'mode':s['mode'],'Gate5':s['gate5'],'data_and_code_artifacts':s['artifacts'],'analysis_runs':s['runs'],'analysis_not_performed':s.get('no_analyses',{}),'checklist_audit':result,'prisma_validated':prisma_valid,'prisma_detail':prisma_detail,'limitations':['No reporting export implies methodological quality or independent human verification.','Unresolved gaps are retained.'],'external_destination_receipt':'not_claimed','handoff_target':'local_PI'};write(out/'manuscript-handoff.json',handoff)
    complete=result['reporting_complete'] and prisma_valid and s['mode']=='production';write(out/'reporting-readiness.json',{'mode':s['mode'],'reporting_complete':complete,'checklist':result,'PRISMA_valid':prisma_valid,'Gate6_not_automatically_approved':True})
    (out/'index.html').write_text('<meta charset="utf-8"><h1>Stage6 '+html.escape(s['mode'])+' reporting delivery</h1><p>Reporting complete: '+str(complete)+'</p><p>Missing items and count gaps remain in checklists/gaps.json and manuscript-handoff.json.</p><a href="manuscript-handoff.json">Local handoff</a><br><a href="checklists/combined.csv">Checklist CSV</a>',encoding='utf-8')
    s['export']={'directory':str(out.resolve()),'reporting_complete':complete,'files':{str(x.resolve()):sha(x) for x in out.rglob('*') if x.is_file()}};event(root,'Stage6_exported',s['export']);save(root,s);return s['export']

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);q=p.add_subparsers(dest='cmd',required=True)
    z=q.add_parser('init');z.add_argument('--mode',choices=['production','review','simulation'],default='production');z.add_argument('--upstream-manifest')
    z=q.add_parser('register');z.add_argument('--id',required=True);z.add_argument('--kind',choices=sorted(KINDS),required=True);z.add_argument('--path',required=True);z.add_argument('--source-root')
    z=q.add_parser('decide');z.add_argument('--decision',required=True)
    q.add_parser('dataset');z=q.add_parser('run');z.add_argument('--rscript',default='Rscript')
    z=q.add_parser('no-analysis');z.add_argument('--reason',required=True);z.add_argument('--requested-method',default='')
    for name in ['audit','status','sof','freeze','export']:q.add_parser(name)
    a=p.parse_args()
    try:
        if a.cmd=='init':ans=init(a.root,a.mode,a.upstream_manifest)
        elif a.cmd=='register':ans=register(a.root,a.id,a.kind,a.path,a.source_root)
        elif a.cmd=='decide':ans=decide(a.root,read(a.decision))
        elif a.cmd=='dataset':ans=prepare_dataset(a.root)
        elif a.cmd=='run':ans=run(a.root,a.rscript)
        elif a.cmd=='no-analysis':ans=no_analysis(a.root,a.reason,a.requested_method)
        elif a.cmd=='sof':ans=sof(a.root)
        elif a.cmd=='freeze':ans=freeze(a.root)
        elif a.cmd=='export':ans=export(a.root)
        elif a.cmd=='status':s=current(a.root);save(a.root,s);ans=s['status']
        else:ans=preflight(a.root)
        print(json.dumps(ans,ensure_ascii=False,indent=2));return 0
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired) as e:print(str(e),file=sys.stderr);return 2

if __name__=='__main__':raise SystemExit(main())
