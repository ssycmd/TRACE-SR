#!/usr/bin/env python3
"""Stage 5 publication-first, dual-location and participant-set reconciliation."""
import argparse
import hashlib
import json
import math
from pathlib import Path

PUBLICATION={'publication_main','publication_correction','publication_supplement'}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def number(v): return type(v) in {int,float} and math.isfinite(v)

def audit(rows,base):
    base=Path(base); errors=[]; warnings=[]; lookup={}; ready=[]; hashes={}
    def fail(ident,code,detail=''): errors.append({'record_id':ident,'code':code,'detail':detail})
    def anchor(ident,check):
        status=check.get('status')
        if status not in {'reported','not_reported','conflicting'}: fail(ident,'DUAL_CHECK_STATUS_MISSING')
        path=check.get('path',''); p=base/path
        if not path or not p.is_file() or sha(p)!=check.get('sha256'): fail(ident,'SOURCE_HASH_INVALID',path)
        else:
            hashes[str(p.resolve())]=sha(p)
            if p.suffix=='.txt' and check.get('quote') and check['quote'] not in p.read_text(): fail(ident,'QUOTE_NOT_IN_SOURCE',path)
        if not check.get('location'): fail(ident,'SOURCE_LOCATION_MISSING')
        if status in {'reported','conflicting'} and (not check.get('quote') or not number(check.get('value'))): fail(ident,'VALUE_OR_QUOTE_MISSING')
        if status=='not_reported' and not check.get('checked_scope'): fail(ident,'ABSENCE_SEARCH_NOT_DOCUMENTED')
        return status
    for row in rows:
        ident=row.get('extraction_id','?'); start=len(errors)
        if ident=='?' or ident in lookup: fail(ident,'DUPLICATE_OR_MISSING_ID')
        lookup[ident]=row
        if type(row.get('analysis_ready')) is not bool: fail(ident,'READY_FLAG_NOT_BOOLEAN')
        if type(row.get('publication_available')) is not bool: fail(ident,'PUBLICATION_AVAILABILITY_NOT_BOOLEAN')
        for field in ['quantity','population','cohort_id','time_window','unit','source_role','definition']:
            if not row.get(field): fail(ident,'SEMANTIC_LABEL_MISSING',field)
        if not number(row.get('selected_value')): fail(ident,'NUMERIC_VALUE_MISSING')
        if row.get('quantity') in {'participants','events','sites'} and (type(row.get('selected_value')) is not int or row['selected_value']<0): fail(ident,'COUNT_NOT_NONNEGATIVE_INTEGER')
        exception=row.get('PI_source_exception',{})
        valid_exception=all(exception.get(k) for k in ['approved_by','approved_at','reason'])
        if row.get('source_role')=='registry':
            warnings.append({'record_id':ident,'code':'REGISTRY_SUPPLEMENTAL_SOURCE','detail':'planned enrollment/sites may differ from actual publication values'})
            provisional=row.get('value_use')=='supplemental_provisional' and row.get('analysis_ready') is False
            if row.get('publication_available') is True and not valid_exception and not provisional: fail(ident,'REGISTRY_OVERRIDES_PUBLICATION')
            if row.get('analysis_ready') and not valid_exception: fail(ident,'REGISTRY_NOT_FINAL_WITHOUT_PI_EXCEPTION')
            registry=row.get('registry_check',{})
            anchor(ident,registry)
            if registry.get('value')!=row.get('selected_value'): fail(ident,'REGISTRY_VALUE_NOT_SUPPORTED')
            if row.get('registry_status') not in {'planned','actual','unclear'}: fail(ident,'REGISTRY_PLANNED_ACTUAL_UNSPECIFIED')
            if row.get('analysis_ready') and row.get('registry_status')!='actual': fail(ident,'PLANNED_OR_UNCLEAR_REGISTRY_VALUE_NOT_FINAL_ACTUAL')
        elif row.get('source_role') not in PUBLICATION: fail(ident,'INVALID_SOURCE_ROLE')
        text=row.get('text_check',{}); table=row.get('table_check',{})
        s1=anchor(ident,text); s2=anchor(ident,table)
        if not table.get('table_identity'): fail(ident,'TABLE_IDENTITY_MISSING')
        if row.get('quantity') in {'participants','sites','baseline'} and table.get('table_identity')!='Table 1': fail(ident,'TABLE1_CROSSCHECK_REQUIRED')
        if text.get('source_role') not in PUBLICATION or table.get('source_role') not in PUBLICATION:
            fail(ident,'CROSSCHECK_MUST_READ_PUBLICATION')
        if text.get('population')!=row.get('population') or table.get('population')!=row.get('population'):
            fail(ident,'CROSSCHECK_POPULATION_MISMATCH')
        checks=[text,table]
        authoritative=row.get('authoritative_check')
        if authoritative is not None:
            if not isinstance(authoritative,dict):
                fail(ident,'INVALID_AUTHORITATIVE_CHECK')
            else:
                anchor(ident,authoritative)
                if authoritative.get('source_role') not in PUBLICATION or authoritative.get('population')!=row.get('population'):
                    fail(ident,'AUTHORITATIVE_POPULATION_OR_ROLE_MISMATCH')
                if authoritative.get('location') in {text.get('location'),table.get('location')} and authoritative.get('path') in {text.get('path'),table.get('path')}:
                    warnings.append({'record_id':ident,'code':'AUTHORITATIVE_SOURCE_REUSED','detail':'Not independent corroboration'})
                checks.append(authoritative)
        observed=[c.get('value') for c in checks if c.get('status')=='reported']
        resolution=row.get('conflict_resolution',{})
        resolved=all(resolution.get(k) for k in ['selected_value','reason','verified_by','verified_at'])
        conflict=any(c.get('status')=='conflicting' for c in checks) or len(set(observed))>1
        if conflict and not resolved: fail(ident,'TEXT_TABLE_CONFLICT_UNRESOLVED')
        if conflict and resolved and resolution['selected_value']!=row.get('selected_value'): fail(ident,'RESOLUTION_VALUE_MISMATCH')
        if row.get('source_role') in PUBLICATION and not conflict:
            if not observed: fail(ident,'NO_PUBLICATION_VALUE_REPORTED')
            elif row.get('selected_value') not in observed: fail(ident,'SELECTED_VALUE_NOT_SUPPORTED')
        if row.get('quantity')=='participants':
            if row.get('set_role') not in {'overall','arm','subgroup'}: fail(ident,'PARTICIPANT_SET_ROLE_MISSING')
            if not isinstance(row.get('coverage'),list) or not row.get('coverage') or not all(isinstance(v,str) and v for v in row['coverage']) or len(set(row['coverage']))!=len(row['coverage']): fail(ident,'PARTICIPANT_COVERAGE_MISSING_OR_DUPLICATE')
            if row.get('population') not in {'screened','enrolled','randomized','treated','ITT','modified_ITT','per_protocol','safety','analyzed'}: fail(ident,'PARTICIPANT_POPULATION_UNSPECIFIED')
        if row.get('analysis_ready'):
            if row.get('verification_status') not in {'human_verified','human_corrected'} or not row.get('verified_by') or not row.get('verified_at'):
                fail(ident,'HUMAN_VERIFICATION_MISSING')
            if len(errors)==start: ready.append(ident)
    # Relations are reconciled after all records are loaded, never summing by column name alone.
    for ident,row in lookup.items():
        children=row.get('component_ids',[])
        if row.get('composition')=='sum_disjoint_arms' and not children: fail(ident,'DERIVED_TOTAL_COMPONENTS_MISSING')
        if not children: continue
        if row.get('set_role')!='overall': fail(ident,'DERIVED_TOTAL_MUST_BE_OVERALL')
        if row.get('quantity')!='participants' or row.get('composition')!='sum_disjoint_arms': fail(ident,'UNSUPPORTED_COMPOSITION'); continue
        if len(children)!=len(set(children)): fail(ident,'DUPLICATE_COMPONENT')
        covered=set(); total=0; valid=True
        for child in children:
            c=lookup.get(child)
            if not c: fail(ident,'COMPONENT_MISSING',child); valid=False; continue
            if c.get('set_role')!='arm': fail(ident,'OVERALL_OR_SUBGROUP_USED_AS_ARM',child); valid=False
            coverage=set(c.get('coverage',[]))
            if covered & coverage: fail(ident,'OVERLAPPING_PARTICIPANT_SETS',child); valid=False
            covered |= coverage
            for key in ['quantity','population','cohort_id','time_window','unit']:
                if row.get(key)!=c.get(key): fail(ident,'INCOMPATIBLE_COMPONENT_'+key.upper(),child); valid=False
            if number(c.get('selected_value')): total+=c['selected_value']
        if valid and total!=row.get('selected_value'): fail(ident,'DISJOINT_SUM_MISMATCH')
        if covered!=set(row.get('coverage',[])): fail(ident,'TOTAL_COVERAGE_MISMATCH')
    bad={e['record_id'] for e in errors}; ready=[i for i in ready if i not in bad]
    freeze=bool(rows) and not errors and len(ready)==len(rows)
    return {'structural_pass':not errors,'analysis_ready_freeze_allowed':freeze,'ready_cell_ids':ready,
        'records':len(rows),'errors':errors,'warnings':warnings,'source_files':hashes,
        'scope':'numeric/identity/source reconciliation plus recorded human checks; not independent scientific confirmation'}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--input',required=True); p.add_argument('--source-root',required=True)
    p.add_argument('--output',required=True); p.add_argument('--require-freeze',action='store_true'); a=p.parse_args()
    try:
        rows=[json.loads(s) for s in Path(a.input).read_text().splitlines() if s.strip()]
        result=audit(rows,a.source_root); result.update(input_path=str(Path(a.input).resolve()),input_sha256=sha(a.input))
        Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0 if result['structural_pass'] and (not a.require_freeze or result['analysis_ready_freeze_allowed']) else 2
    except (ValueError,KeyError,TypeError,OSError) as e: p.exit(2,str(e)+'\n')

if __name__=='__main__': raise SystemExit(main())
