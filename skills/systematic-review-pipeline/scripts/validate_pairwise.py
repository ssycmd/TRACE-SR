#!/usr/bin/env python3
"""Numerical validation against independent Python formulae and published BCG example."""
import argparse
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

SPEC=importlib.util.spec_from_file_location('pairwise_runner',Path(__file__).with_name('run_pairwise.py'))
runner=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(runner)

def plan(measure,method,mode='synthetic_validation'):
    return dict(analysis_id=measure+'-'+method,measure=measure,method=method,inference='z_95',
        outcome_id='validation_outcome',time_window='90 days',treatment='A',control='B',design='parallel_RCT',
        analysis_population='ITT',unit='ratio' if measure in {'OR','RR'} else ('proportion_difference' if measure=='RD' else 'score'),
        event_direction='lower_is_better',endpoint_or_change='endpoint',run_mode=mode,PI_approval={'status':'validation_only'})

def fixture(root,measure,method,bcg=False):
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    mode='published_benchmark' if bcg else 'synthetic_validation'; p=plan(measure,method,mode)
    if bcg:
        result=subprocess.run(['Rscript','-e','write.csv(metadat::dat.bcg,stdout(),row.names=FALSE)'],capture_output=True,text=True,check=True)
        import io
        source=list(csv.DictReader(io.StringIO(result.stdout)))
        specs=[(int(x['tpos']),int(x['tpos'])+int(x['tneg']),int(x['cpos']),int(x['cpos'])+int(x['cneg'])) for x in source]
    elif measure in {'OR','RR','RD'}: specs=[(12,100,25,110),(30,120,18,100),(45,90,15,90),(8,80,12,80)]
    else: specs=[(10,2,20,8,3,22),(15,4,32,14,3,30),(12,2.5,25,8,2,28),(9,2,40,10,2.5,36)]
    rows=[]
    for i,s in enumerate(specs,1):
        ident=('BCG' if bcg else 'SYN')+f'{i:02d}'
        source=root/(ident+'.txt'); source.write_text(('Published package benchmark' if bcg else 'SYNTHETIC VALIDATION FIXTURE')+'\n'+str(s)+'\n')
        r={k:p[k] for k in ['outcome_id','time_window','treatment','control','design','analysis_population','unit','endpoint_or_change']}
        r.update(study_id=ident,source_cell_ids=[ident+'-CELL'],adjusted=False,dependence_group=None,data_mode=mode,
            analysis_ready=False,verification_status='unverified',quote_verification='unverified',
            fixture_status='validation_fixture',source={'path':source.name,'sha256':runner.sha(source),'location':'fixture tuple',
            'quote':str(s),'external_origin':'https://wviechtb.github.io/metafor/reference/rma.uni.html' if bcg else 'synthetic'})
        if measure in {'OR','RR','RD'}:
            r.update(treatment_events=s[0],treatment_total=s[1],control_events=s[2],control_total=s[3])
        else:
            r.update(treatment_mean=s[0],treatment_sd=s[1],treatment_total=s[2],control_mean=s[3],control_sd=s[4],control_total=s[5])
        rows.append(r)
    inp=root/'input.jsonl'; inp.write_text(''.join(json.dumps(r)+'\n' for r in rows)); pp=root/'plan.json'; runner.save(pp,p)
    return rows,p,inp,pp

def individual(r,measure):
    n,m=r['treatment_total'],r['control_total']
    if measure in {'OR','RR','RD'}:
        a,c=r['treatment_events'],r['control_events']; b,d=n-a,m-c
        if measure=='OR': return math.log(a*d/(b*c)),1/a+1/b+1/c+1/d
        if measure=='RR': return math.log((a/n)/(c/m)),1/a-1/n+1/c-1/m
        return a/n-c/m,(a/n)*(1-a/n)/n+(c/m)*(1-c/m)/m
    diff=r['treatment_mean']-r['control_mean']; s1,s2=r['treatment_sd'],r['control_sd']
    if measure=='MD': return diff,s1*s1/n+s2*s2/m
    df=n+m-2; pooled=math.sqrt(((n-1)*s1*s1+(m-1)*s2*s2)/df)
    correction=math.exp(math.lgamma(df/2)-0.5*math.log(df/2)-math.lgamma((df-1)/2))
    g=correction*diff/pooled
    return g,1/n+1/m+g*g/(2*(n+m))

def independent_pool(y,v,method):
    k=len(y); w=[1/x for x in v]; sw=sum(w); fixed=sum(a*b for a,b in zip(w,y))/sw
    Q=sum(a*(b-fixed)**2 for a,b in zip(w,y)); C=sw-sum(a*a for a in w)/sw
    if method=='FE': tau=0.0
    elif method=='DL': tau=max(0,(Q-(k-1))/C)
    else:
        # Independently minimize the restricted negative log likelihood, intercept only.
        def objective(t):
            weights=[1/(x+t) for x in v]; total=sum(weights); mu=sum(a*b for a,b in zip(weights,y))/total
            return sum(math.log(x+t) for x in v)+math.log(total)+sum(a*(b-mu)**2 for a,b in zip(weights,y))
        low=0.0; high=max(1.0,max(y)-min(y),max(v))**2*100
        g=(math.sqrt(5)-1)/2
        for _ in range(250):
            c=high-g*(high-low); d=low+g*(high-low)
            if objective(c)<objective(d): high=d
            else: low=c
        optimum=(low+high)/2; tau=0.0 if objective(0)<=objective(optimum) else optimum
    weights=[1/(x+tau) for x in v]; mu=sum(a*b for a,b in zip(weights,y))/sum(weights); se=math.sqrt(1/sum(weights))
    typical_variance=(k-1)/C
    return dict(estimate_analysis=mu,se=se,ci_lower_analysis=mu-1.959963984540054*se,
        ci_upper_analysis=mu+1.959963984540054*se,tau2=tau,Q=Q,
        I2=(max(0,(Q-k+1)/Q)*100 if method=='FE' and Q else (100*tau/(tau+typical_variance))))

def validate_all(out):
    out=Path(out)
    if out.exists() and any(out.iterdir()): raise ValueError('validation output must be new/empty')
    out.mkdir(parents=True,exist_ok=True); checks=[]
    for measure in ['OR','RR','RD','MD','SMD']:
        for method in ['FE','DL','REML']:
            folder=out/(measure+'-'+method); rows,p,inp,pp=fixture(folder/'fixture',measure,method)
            status=runner.execute(inp,pp,folder/'results',folder/'fixture')
            if status: raise AssertionError((measure,method,status))
            effectrows=list(csv.DictReader((folder/'results/study_effects.csv').open()))
            expected=[individual(r,measure) for r in rows]
            emax=max(max(abs(float(r['yi'])-e[0]),abs(float(r['vi'])-e[1])) for r,e in zip(effectrows,expected))
            actual=runner.read(folder/'results/results.json')['result']; ref=independent_pool([x[0] for x in expected],[x[1] for x in expected],method)
            errors={key:abs(actual[key]-ref[key]) for key in ref}
            tolerance=2e-4 if method=='REML' else 1e-9
            assert emax<1e-10,(measure,'effect mismatch',emax)
            assert max(errors.values())<tolerance,(measure,method,errors)
            assert abs(sum(float(r['weight_percent']) for r in effectrows)-100)<1e-8
            checks.append(dict(measure=measure,method=method,k=len(rows),passed=True,individual_max_abs_error=emax,
                pooled_abs_errors=errors,tolerance=tolerance,result=actual,forest='results/forest.pdf'))
    folder=out/'published-BCG-RR-REML'; rows,p,inp,pp=fixture(folder/'fixture','RR','REML',True)
    assert runner.execute(inp,pp,folder/'results',folder/'fixture')==0
    r=runner.read(folder/'results/results.json')['result']
    known={'estimate_analysis':-0.7145,'se':0.1798,'ci_lower_analysis':-1.0669,'ci_upper_analysis':-0.3622,'tau2':0.3132,'Q':152.2330,'I2':92.22}
    for k,v in known.items(): assert abs(r[k]-v)<(0.005 if k=='I2' else 0.0001),(k,r[k],v)
    checks.append(dict(measure='RR',method='REML',k=13,passed=True,benchmark='official metafor BCG example',
        source='https://wviechtb.github.io/metafor/reference/rma.uni.html',published_rounded_values=known,result=r))
    result={'validation_runs':len(checks),'passed':all(c['passed'] for c in checks),
        'independent_method':'Python stdlib effect formulae, inverse-variance FE/DL and separately optimized REML',
        'clinical_accuracy_claim':False,'checks':checks}
    runner.save(out/'numerical-validation.json',result)
    print(json.dumps({'validation_runs':len(checks),'passed':True,'output':str(out)},indent=2))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out-dir',required=True); a=p.parse_args(); validate_all(a.out_dir)
