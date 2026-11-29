#!/usr/bin/env python3
"""Validated two-arm parallel-study pairwise MA via R metafor; no auto-install."""
import argparse
import csv
import hashlib
import json
import math
from html import escape
import shutil
import subprocess
import sys
from datetime import datetime,timezone
from pathlib import Path

MEASURES={'OR','RR','RD','MD','SMD'}
METHODS={'FE','DL','REML'}

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def save(p,obj): Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def number(x): return type(x) in {int,float} and math.isfinite(x)

def svg_forest(out,plan,result):
    with (out/'study_effects.csv').open() as f: rows=list(csv.DictReader(f))
    ratio=plan['measure'] in {'OR','RR'}
    transform=math.log if ratio else lambda x:x
    values=[transform(float(r[k])) for r in rows for k in ['ci_lower','ci_upper']]
    values += [transform(result['ci_lower']),transform(result['ci_upper']),0]
    lo,hi=min(values),max(values); pad=max((hi-lo)*0.1,0.1); lo-=pad; hi+=pad
    x=lambda v:320+(transform(v)-lo)/(hi-lo)*410
    height=220+28*len(rows)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="{height}" viewBox="0 0 1040 {height}">',
           '<rect width="100%" height="100%" fill="white"/>']
    def text(xp,yp,s,size=13): parts.append(f'<text x="{xp}" y="{yp}" font-family="Arial,sans-serif" font-size="{size}" fill="#172B4D">{escape(str(s))}</text>')
    single=plan.get('analysis_kind')=='single_study'
    text(20,28,plan['run_mode']+' — '+plan['measure']+(' single-study effect (not MA)' if single else ' pairwise MA'),18)
    text(20,51,plan['treatment']+' vs '+plan['control']+'; '+plan['outcome_id']+'; '+plan['time_window'])
    text(20,78,'Study'); text(775,78,plan['measure']+' [95% CI]'); text(940,78,'Weight')
    baseline=106+28*len(rows)
    parts.append(f'<line x1="{x(1 if ratio else 0):.3f}" y1="87" x2="{x(1 if ratio else 0):.3f}" y2="{baseline}" stroke="#A0A0A0" stroke-dasharray="4,4"/>')
    for i,r in enumerate(rows):
        y=104+i*28; est,l,u=[float(r[k]) for k in ['effect','ci_lower','ci_upper']]
        weight=float(r['weight_percent']); size=3+math.sqrt(weight)*0.8
        text(20,y+4,r['study_id'])
        parts.append(f'<line x1="{x(l):.3f}" x2="{x(u):.3f}" y1="{y}" y2="{y}" stroke="#17365D"/>')
        parts.append(f'<rect x="{x(est)-size/2:.3f}" y="{y-size/2:.3f}" width="{size:.3f}" height="{size:.3f}" fill="#17365D"/>')
        text(775,y+4,f'{est:.3f} [{l:.3f}, {u:.3f}]'); text(940,y+4,f'{weight:.1f}%')
    y=baseline-3; est,l,u=[result[k] for k in ['estimate','ci_lower','ci_upper']]
    if not single: parts.append(f'<polygon points="{x(l):.3f},{y} {x(est):.3f},{y-6} {x(u):.3f},{y} {x(est):.3f},{y+6}" fill="#B7410E"/>')
    if not single:
        text(20,y+4,plan['method']+' pooled'); text(775,y+4,f'{est:.3f} [{l:.3f}, {u:.3f}]')
    for j in range(5):
        value=lo+(hi-lo)*j/4; xpos=320+410*j/4
        text(xpos-12,baseline+30,f'{math.exp(value) if ratio else value:.2f}',11)
    text(320,baseline+53,plan['measure']+(' (log-spaced axis)' if ratio else ''))
    text(20,baseline+80,'Single-study normal-z 95% CI; heterogeneity not estimable.' if single else f'I²={result["I2"]:.2f}%; tau²={result["tau2"]:.5f}; inverse variance; normal-z 95% CI')
    text(20,baseline+101,'Direction: '+plan['event_direction']+'. Small-study uncertainty requires researcher review.',12)
    parts.append('</svg>'); (out/'forest.svg').write_text('\n'.join(parts),encoding='utf-8')

def validate(rows,plan,base):
    errors=[]; warnings=[]; seen=set()
    required=['analysis_id','measure','method','outcome_id','time_window','treatment','control',
        'design','analysis_population','unit','event_direction','endpoint_or_change','run_mode','PI_approval']
    for k in required:
        if not plan.get(k): errors.append('plan missing '+k)
    if plan.get('measure') not in MEASURES: errors.append('unsupported effect measure')
    if plan.get('method') not in METHODS: errors.append('unsupported estimator')
    if plan.get('inference')!='z_95': errors.append('only explicit z_95 inference supported')
    mode=plan.get('run_mode')
    if mode not in {'production','review','simulation','synthetic_validation','published_benchmark'}: errors.append('invalid run mode')
    approval=plan.get('PI_approval',{})
    if not isinstance(approval,dict): errors.append('invalid approval object'); approval={}
    if mode=='production' and not all(approval.get(k) for k in ['approved_by','approved_at','statement']): errors.append('production plan requires dated PI approval')
    if mode in {'review','simulation'} and (not all(approval.get(k) for k in ['approved_by','approved_at','statement']) or approval.get('calculation_permission') is not True):
        errors.append('review/simulation computation requires explicit dated PI calculation permission')
    if mode in {'production','review','simulation'}:
        ref=plan.get('provenance_audit',{})
        p=Path(base)/ref.get('path','')
        if not p.is_file() or sha(p)!=ref.get('sha256'):
            errors.append('production requires current source-provenance audit with hash')
        else:
            audited=read(p)
            if mode=='production' and not audited.get('analysis_ready_freeze_allowed'): errors.append('source-provenance audit is not ready')
            if mode!='production' and not audited.get('structural_pass'): errors.append('review provenance structure is invalid')
            source=Path(audited.get('input_path',''))
            if not source.is_file() or sha(source)!=audited.get('input_sha256'): errors.append('provenance input changed after audit')
            source_rows={}
            if source.is_file() and sha(source)==audited.get('input_sha256'):
                source_rows={x['extraction_id']:x for x in (json.loads(s) for s in source.read_text().splitlines() if s.strip())}
            for name,expected in audited.get('source_files',{}).items():
                if not Path(name).is_file() or sha(name)!=expected: errors.append('audited publication changed: '+name)
            ids=set(audited.get('ready_cell_ids',[])) if mode=='production' else set(source_rows)
            for row in rows:
                if isinstance(row,dict) and not set(row.get('source_cell_ids',[]))<=ids:
                    errors.append('pairwise source extraction IDs not verified by provenance audit')
                if not isinstance(row,dict): continue
                fields=(['treatment_events','treatment_total','control_events','control_total']
                        if plan.get('measure') in {'OR','RR','RD'} else
                        ['treatment_mean','treatment_sd','treatment_total','control_mean','control_sd','control_total'])
                mapping=row.get('source_fields',{})
                for field in fields:
                    sid=mapping.get(field); entry=source_rows.get(sid,{})
                    if not sid or sid not in ids or sid not in row.get('source_cell_ids',[]):
                        errors.append('unverified per-number source mapping: '+field); continue
                    if entry.get('selected_value')!=row.get(field): errors.append('numeric value differs from audited source: '+field)
                    kind='participants' if field.endswith('_total') else 'events' if field.endswith('_events') else 'standard_deviation' if field.endswith('_sd') else 'mean'
                    arm=row.get('treatment' if field.startswith('treatment_') else 'control')
                    if entry.get('quantity')!=kind or entry.get('set_role')!='arm' or set(entry.get('coverage',[]))!={arm}:
                        errors.append('wrong quantity/arm/overall source used for '+field)
                    if row.get('source_time_window') and entry.get('time_window')!=row['source_time_window']:
                        errors.append('source time window differs for '+field)
                    if kind in {'events','participants'} and entry.get('unit') and entry['unit'] not in {'patients','participants','patients_with_event'}:
                        errors.append('occurrences/lesions/percentages are not unique-patient counts: '+field)
                    if entry.get('population')!=row.get('analysis_population') or entry.get('cohort_id')!=row.get('study_id'):
                        errors.append('source cohort/population differs for '+field)
    if mode in {'synthetic_validation','published_benchmark'} and approval.get('status')!='validation_only': errors.append('nonproduction must be explicitly validation_only')
    if plan.get('design')!='parallel_RCT': errors.append('runner supports independent parallel RCTs only; other designs require researcher handoff')
    if plan.get('event_direction') not in {'higher_is_better','lower_is_better'}: errors.append('explicit outcome direction required')
    if plan.get('endpoint_or_change')!='endpoint': errors.append('only independent endpoint data supported')
    single=plan.get('analysis_kind')=='single_study'
    if plan.get('analysis_kind','pairwise') not in {'pairwise','single_study'}: errors.append('unsupported analysis kind')
    if single and len(rows)!=1: errors.append('single-study effect requires exactly one study')
    if not single and len(rows)<2: errors.append('at least two independent studies required')
    keys=['outcome_id','time_window','treatment','control','design','analysis_population','unit','endpoint_or_change']
    measure=plan.get('measure')
    if measure in {'OR','RR','RD'} and plan.get('unit') in {'event_occurrences','events','lesions','percentage_only','unclear_patients_or_events'}:
        errors.append('binary RR/OR/RD requires unique-patient outcomes, not event occurrences or lesions')
    for i,r in enumerate(rows):
        if not isinstance(r,dict): errors.append('row must be object'); continue
        ident=r.get('study_id',str(i))
        if not r.get('study_id') or ident in seen: errors.append(ident+': missing/duplicate study ID')
        seen.add(ident)
        for k in keys:
            if r.get(k)!=plan.get(k): errors.append(ident+': mismatched '+k)
        if r.get('adjusted') is not False: errors.append(ident+': raw-arm runner requires unadjusted estimand')
        if r.get('dependence_group'): errors.append(ident+': dependent effects/shared controls require external handling')
        if not r.get('source_cell_ids'): errors.append(ident+': source extraction IDs required')
        if r.get('data_mode')!=mode: errors.append(ident+': data-mode mismatch')
        if mode=='production':
            if r.get('analysis_ready') is not True or r.get('verification_status') not in {'human_verified','human_corrected'} or not r.get('verified_by') or not r.get('verified_at'):
                errors.append(ident+': dated human verification and analysis-ready status required')
            if r.get('quote_verification') not in {'human_verified','human_corrected'}: errors.append(ident+': quote verification required')
        elif mode in {'synthetic_validation','published_benchmark'}:
            if r.get('fixture_status')!='validation_fixture': errors.append(ident+': explicit fixture status required')
        src=r.get('source',{})
        if not isinstance(src,dict): errors.append(ident+': source must be object'); src={}
        p=Path(base)/src.get('path','')
        if not src.get('quote') or not src.get('location'): errors.append(ident+': source quote/location required')
        if not p.is_file() or sha(p)!=src.get('sha256'): errors.append(ident+': source hash missing/stale')
        elif p.suffix.lower()=='.txt' and src.get('quote') not in p.read_text(encoding='utf-8'): errors.append(ident+': quote not found in source')
        for arm in ['treatment','control']:
            n=r.get(arm+'_total')
            if type(n) is not int or n<2: errors.append(ident+': invalid '+arm+' sample size'); continue
            if measure in {'OR','RR','RD'}:
                e=r.get(arm+'_events')
                if type(e) is not int or not 0<=e<=n: errors.append(ident+': invalid event count')
                elif e==0 or e==n: errors.append(ident+': zero/extreme cell needs prespecified specialist handling; no silent continuity correction')
            else:
                mean=r.get(arm+'_mean'); sd=r.get(arm+'_sd')
                if not number(mean) or not number(sd) or sd<=0: errors.append(ident+': mean and positive SD required (not SE)')
    if len(rows)<10: warnings.append('Few studies: heterogeneity and normal-z inference may be unstable; no funnel/Egger test executed.')
    if mode in {'synthetic_validation','published_benchmark'}: warnings.append('Validation-only data: not human-verified clinical evidence and not a Gate 5 approval.')
    if mode in {'review','simulation'}:
        warnings.append('Actual calculation for '+mode+' only: no human verification or formal freeze is conferred.')
    warnings.append('No automatic transitivity, clinical poolability or risk-of-bias approval; normal-z 95% CI is explicit, not HKSJ.')
    return {'input_validation_pass':not errors,'errors':errors,'warnings':warnings,'run_mode':mode}

def execute(input_path,plan_path,out,base,rscript='Rscript'):
    rows=[json.loads(s) for s in Path(input_path).read_text().splitlines() if s.strip()]
    plan=read(plan_path); result=validate(rows,plan,base)
    out=Path(out)
    if out.exists() and any(out.iterdir()): raise ValueError('output directory must be new/empty')
    out.mkdir(parents=True,exist_ok=True); save(out/'input-audit.json',result)
    if not result['input_validation_pass']: return 2
    executable=shutil.which(rscript)
    if not executable: raise ValueError('Rscript unavailable; prepare researcher handoff or explicitly install R')
    cols=['study_id','data_mode','treatment_events','treatment_total','control_events','control_total',
          'treatment_mean','treatment_sd','control_mean','control_sd']
    with (out/'validated-input.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader()
        for r in rows: w.writerow({k:r.get(k,'') for k in cols})
    shutil.copyfile(input_path,out/'source-input.jsonl'); shutil.copyfile(plan_path,out/'analysis-plan.json')
    backend=Path(__file__).with_name('pairwise_backend.R')
    command=[executable,str(backend),str((out/'validated-input.csv').resolve()),str(out.resolve()),plan['measure'],plan['method']]
    if plan.get('analysis_kind')=='single_study': command.append('single_study')
    run=subprocess.run(command,text=True,capture_output=True,timeout=180)
    (out/'R.log').write_text(run.stdout+run.stderr)
    if run.returncode:
        save(out/'execution-failure.json',{'returncode':run.returncode,'log':'R.log','status':'not_completed'})
        return 3
    required=['pooled.csv','study_effects.csv','forest.pdf','runtime.csv','sessionInfo.txt','model.rds']
    if any(not (out/name).is_file() or (out/name).stat().st_size==0 for name in required):
        raise ValueError('backend did not produce all required outputs; see R.log')
    with (out/'pooled.csv').open() as f: pooled=list(csv.DictReader(f))[0]
    numeric={'k','estimate_analysis','se','ci_lower_analysis','ci_upper_analysis','estimate','ci_lower','ci_upper','p_value','tau2','Q','Q_df','Q_p','I2','H2'}
    for k in numeric: pooled[k]=float(pooled[k])
    if not all(math.isfinite(pooled[k]) for k in numeric): raise ValueError('nonfinite backend result')
    if pooled['k']!=len(rows): raise ValueError('backend omitted input studies')
    with (out/'runtime.csv').open() as f: runtime=list(csv.DictReader(f))[0]
    if runtime!={'R':'4.4.2','metafor':'4.8.0'}: result['warnings'].append('Runtime differs from release-validated R 4.4.2 / metafor 4.8.0; rerun numerical validation before relying on results.')
    svg_forest(out,plan,pooled)
    save(out/'results.json',{'analysis_id':plan['analysis_id'],'run_mode':plan['run_mode'],
        'status':('computed_requires_scientific_review' if plan['run_mode']=='production' else 'computed_'+plan['run_mode']+'_not_formal_freeze'),'formal_freeze_allowed':False,'result':pooled,'warnings':result['warnings'],
        'orientation':{'treatment':plan['treatment'],'control':plan['control'],'event_direction':plan['event_direction']},
        'analysis_kind':plan.get('analysis_kind','pairwise'),'heterogeneity_assessed':plan.get('analysis_kind')!='single_study','human_gate5_approved_by_runner':False})
    paths={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='run-manifest.json'}
    save(out/'run-manifest.json',{'workflow_version':'1.7.0','created_at':datetime.now(timezone.utc).isoformat(),
        'input_sha256':sha(input_path),'plan_sha256':sha(plan_path),'backend_sha256':sha(backend),
        'runner_sha256':sha(__file__),'Rscript':executable,'command':command,'files':paths,
        'upstream_modified':False,'run_mode':plan['run_mode']})
    return 0

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True); p.add_argument('--plan',required=True); p.add_argument('--out-dir',required=True)
    p.add_argument('--source-root',required=True); p.add_argument('--rscript',default='Rscript'); a=p.parse_args()
    try: return execute(a.input,a.plan,a.out_dir,a.source_root,a.rscript)
    except (OSError,ValueError,TypeError,KeyError,subprocess.TimeoutExpired) as e:
        print(str(e),file=sys.stderr); return 2

if __name__=='__main__': raise SystemExit(main())
