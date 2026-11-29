#!/usr/bin/env python3
"""Audit report/file identity and mandatory supplement search/review records."""
import argparse,hashlib,json,re
from pathlib import Path

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def norm(v):return re.sub(r'\s+',' ',str(v or '').strip()).casefold()
def doi(v):return re.sub(r'^(https?://(dx\.)?doi.org/|doi:\s*)','',norm(v))
def audit(obj,base,require_supplements=True):
 base=Path(base);errors=[];hashes={};docs={};pairs={}
 def fail(code,key='',detail=''):errors.append({'code':code,'id':key,'detail':detail})
 def filecheck(path,digest,key):
  f=(base/str(path or '')).resolve()
  if not path or not f.is_file() or sha(f)!=digest:fail('SOURCE_FILE_HASH_INVALID',key,str(f));return None
  hashes[str(f)]=digest;return f
 reports=obj.get('reports',[])
 if not isinstance(reports,list) or not reports:fail('EMPTY_REPORT_SCOPE');reports=[]
 for r in reports:
  if not r.get('record_id') or not r.get('report_id') or r['report_id'] in pairs:fail('INVALID_OR_DUPLICATE_REPORT',r.get('report_id',''));continue
  pairs[r['report_id']]=r['record_id']
 report_meta={r.get('report_id'):r for r in reports}
 for r in reports:
  if r.get('duplicate_of_report_id'):
   lr=r.get('linkage_review',{})
   if r['duplicate_of_report_id']==r['report_id'] or r['duplicate_of_report_id'] not in pairs or not all(lr.get(k) for k in ['reviewed_by','reviewed_at','evidence']):fail('DUPLICATE_LINK_NOT_VERIFIED',r['report_id'])
 for d in obj.get('documents',[]):
  key=d.get('document_id','');rid=d.get('report_id')
  if not key or key in docs:fail('INVALID_OR_DUPLICATE_DOCUMENT',key);continue
  docs[key]=d
  if rid not in pairs or d.get('record_id')!=pairs.get(rid):fail('DOCUMENT_RECORD_REPORT_MISMATCH',key)
  filecheck(d.get('path'),d.get('sha256'),key)
  if d.get('role') not in {'main','supplement','correction'}:fail('INVALID_DOCUMENT_ROLE',key)
  if not d.get('url') or not all(d.get(k) for k in ['checked_by','checked_at']):fail('DOCUMENT_CHECK_METADATA_MISSING',key)
  if d.get('use_status')=='quarantined':
   if not d.get('quarantine_reason'):fail('QUARANTINE_WITHOUT_REASON',key)
   continue
  ex=d.get('expected_identity',{});ob=d.get('observed_identity',{});matched=False
  if d.get('role') in {'supplement','correction'} and d.get('identity_basis')=='publisher_parent_link':
   le=d.get('publisher_link_evidence',{})
   lf=filecheck(le.get('snapshot_path'),le.get('snapshot_sha256'),key)
   if lf and le.get('linked_url')==d.get('url') and all(le.get(k) for k in ['locator','location','excerpt']):matched=True
   else:fail('SUPPLEMENT_PUBLISHER_LINK_UNVERIFIED',key)
  for k in ['doi','pmid']:
   a=(doi if k=='doi' else norm)(ex.get(k));b=(doi if k=='doi' else norm)(ob.get(k))
   if a and b:
    if a!=b:fail('DOCUMENT_IDENTIFIER_CONFLICT',key,k)
    else:matched=True
  if not matched:
   matched=all(ex.get(k) and ob.get(k) and norm(ex[k])==norm(ob[k]) for k in ['title','first_author','year'])
  title=lambda v:re.sub(r'[^\w]','',norm(v))
  if ex.get('title') and ob.get('title') and title(ex['title'])!=title(ob['title']):fail('DOCUMENT_TITLE_CONFLICT',key)
  if not matched:fail('DOCUMENT_IDENTITY_NOT_SUPPORTED',key)
  ev=d.get('identity_evidence',{})
  if not ev.get('location') or not ev.get('excerpt'):fail('DOCUMENT_IDENTITY_ANCHOR_MISSING',key)
  if d.get('content_status') not in ({'full_report','supplement','correction'} if require_supplements else {'full_report','supplement','correction','partial_report','abstract_only'}):fail('NOT_A_REVIEWABLE_REPORT',key)
  if require_supplements and d.get('role')=='main' and d.get('content_status')!='full_report':fail('MAIN_REPORT_CONTENT_MISMATCH',key)
  if d.get('role')!='main':
   parent=next((x for x in obj.get('documents',[]) if x.get('document_id')==d.get('parent_document_id')),None)
   if not parent or parent.get('role')!='main' or parent.get('report_id')!=rid:fail('SUPPLEMENT_PARENT_MISMATCH',key)
 # A shared file hash/path cannot silently represent distinct primary reports.
 for a in docs.values():
  for b in docs.values():
   if a['document_id']>=b['document_id']:continue
   if a.get('use_status')!='quarantined' and b.get('use_status')!='quarantined' and a.get('role')==b.get('role')=='main' and (a.get('sha256')==b.get('sha256') or a.get('path')==b.get('path')) and a.get('report_id')!=b.get('report_id'):
    linked=report_meta.get(a['report_id'],{}).get('duplicate_of_report_id')==b['report_id'] or report_meta.get(b['report_id'],{}).get('duplicate_of_report_id')==a['report_id']
    if not linked:fail('SHARED_MAIN_FILE_NEEDS_LINKAGE',a['document_id'],b['document_id'])
 ledgers=obj.get('supplement_reviews',[]);seen=set();exceptions=[]
 for s in ledgers:
  rid=s.get('report_id','')
  if rid in seen or rid not in pairs:fail('INVALID_SUPPLEMENT_REVIEW_SCOPE',rid)
  seen.add(rid);main=docs.get(s.get('main_document_id'),{})
  if main.get('use_status')=='quarantined' or main.get('content_status')!='full_report' or main.get('role')!='main' or main.get('report_id')!=rid:fail('SUPPLEMENT_MAIN_ID_MISMATCH',rid)
  checks=s.get('search_checks',[])
  if not checks or not {'main_report_mentions','publisher_supplement_section'}<={x.get('route') for x in checks}:fail('SUPPLEMENT_SEARCH_NOT_COMPLETE',rid)
  for c in checks:
   if not all(c.get(k) for k in ['locator','checked_scope','checked_by','checked_at']):fail('SUPPLEMENT_SEARCH_EVIDENCE_MISSING',rid)
   filecheck(c.get('snapshot_path'),c.get('snapshot_sha256'),rid)
   if c.get('result') not in {'searched','access_blocked','technical_failure'}:fail('SUPPLEMENT_SEARCH_RESULT_INVALID',rid)
  found=s.get('discovered',[]);foundids=set()
  for item in found:
   sid=item.get('supplement_id','')
   if not sid or sid in foundids or not item.get('url'):fail('INVALID_DISCOVERED_SUPPLEMENT',rid)
   foundids.add(sid)
   if item.get('status')=='reviewed':
    d=docs.get(item.get('document_id'),{})
    if d.get('use_status')=='quarantined' or d.get('report_id')!=rid or d.get('role') not in {'supplement','correction'}:fail('SUPPLEMENT_DOCUMENT_LINK_MISSING',rid)
    if not item.get('sections_reviewed') or not all(item.get(k) for k in ['relevance_note','data_action','reviewed_by','reviewed_at']):fail('SUPPLEMENT_NOT_READ',rid)
   else:fail('DISCOVERED_SUPPLEMENT_UNREVIEWED',rid,sid)
  registered={d['document_id'] for d in docs.values() if d.get('use_status')!='quarantined' and d.get('report_id')==rid and d.get('role') in {'supplement','correction'}}
  referenced={x.get('document_id') for x in found}
  if not registered<=referenced:fail('REGISTERED_SUPPLEMENT_NOT_ASSESSED',rid)
  complete_checks=all(c.get('result')=='searched' for c in checks)
  status=s.get('status')
  if status=='not_found':
   if found or registered or not complete_checks:fail('UNSUPPORTED_NO_SUPPLEMENT_CLAIM',rid)
  elif status=='reviewed':
   if not found or not complete_checks or any(x.get('status')!='reviewed' for x in found):fail('SUPPLEMENT_REVIEW_INCOMPLETE',rid)
  elif status=='PI_exception':
   x=s.get('exception',{})
   if not all(x.get(k) for k in ['approved_by','approved_at','reason','impact','allowed_scope']) or x.get('allowed_scope') not in {'narrative_only','review_calculation','production_calculation'}:fail('SUPPLEMENT_EXCEPTION_INCOMPLETE',rid)
   else:exceptions.append({'report_id':rid,**x})
  else:fail('SUPPLEMENT_STATUS_UNRESOLVED',rid,str(status))
 if require_supplements and seen!=set(pairs):fail('REPORTS_WITHOUT_SUPPLEMENT_REVIEW',detail=','.join(sorted(set(pairs)-seen)))
 # Explicit, scoped exception may retain unavailable material, never invented review.
 allowed={x['report_id'] for x in exceptions}
 bypass={'DISCOVERED_SUPPLEMENT_UNREVIEWED','SUPPLEMENT_SEARCH_NOT_COMPLETE'}
 unresolved=[e for e in errors if e['code'] in bypass and e['id'] in allowed]
 errors=[e for e in errors if e not in unresolved]
 return {'passed':not errors,'errors':errors,'report_ids':sorted(pairs),'source_files':hashes,'document_files':{str((base/d['path']).resolve()):{'report_id':report_meta.get(d['report_id'],{}).get('duplicate_of_report_id') or d['report_id'],'role':d['role']} for d in docs.values() if d.get('path') and d.get('use_status')!='quarantined'},'exceptions':exceptions,'retained_gaps':unresolved,'scope':'Recorded search, identity and review completeness; not independent semantic/PDF verification.'}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 try:
  r=audit(read(a.manifest),Path(a.manifest).resolve().parent);Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2));return 0 if r['passed'] else 2
 except (OSError,ValueError,TypeError,KeyError) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':raise SystemExit(main())
