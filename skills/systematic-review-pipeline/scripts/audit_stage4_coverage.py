#!/usr/bin/env python3
"""Verify frozen retrieval coverage, PubMed-first routing and ID-bound documents."""
import argparse,csv,hashlib,importlib.util,json
from urllib.parse import urlparse
from pathlib import Path
HERE=Path(__file__).parent

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def jsonl(p):return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def audit(manifest,base):
 base=Path(base);errors=[];sources={};data={}
 def fail(code,key='',detail=''):errors.append({'code':code,'id':key,'detail':detail})
 for kind in ['stage3_inventory','candidates','attempts','documents','decisions']:
  ref=manifest.get(kind,{})
  f=(base/str(ref.get('path',''))).resolve()
  if not ref.get('path') or not f.is_file() or sha(f)!=ref.get('sha256'):fail('INPUT_HASH_INVALID',kind);data[kind]=[]
  else:
   sources[str(f)]=sha(f)
   data[kind]=list(csv.DictReader(f.open(encoding='utf-8-sig'))) if f.suffix.lower()=='.csv' else jsonl(f)
 original=set();ref=manifest.get('stage3_inventory',{})
 for r in data['stage3_inventory']:
  key=ref.get('record_id_field','record_id');field=ref.get('decision_field','decision');ident=r.get(key)
  if not ident:fail('FROZEN_STAGE3_RECORD_ID_MISSING');continue
  decision=str(r.get(field,r.get('final_decision',''))).lower()
  if decision in {'retrieve','unresolved_retrieve'} or (not decision and ref.get('inventory_kind')=='retrieval_candidates'):original.add(ident)
  elif decision not in {'exclude','citation_context','context'}:fail('FROZEN_STAGE3_DISPOSITION_UNSUPPORTED',ident)
 scope={};docs={d.get('document_id'):d for d in data['documents']}
 for c in data['candidates']:
  rid=c.get('report_id');rec=c.get('record_id')
  if not rid or not rec or rid in scope or c.get('stage3_decision') not in {'retrieve','unresolved_retrieve'}:fail('INVALID_FROZEN_CANDIDATE',str(rid))
  scope[rid]=c
 if original!={c.get('record_id') for c in scope.values()}:fail('FROZEN_STAGE3_INVENTORY_MISMATCH',detail='Stage4 candidates must equal the original frozen retrieval IDs')
 spec=importlib.util.spec_from_file_location('source_package',HERE/'audit_source_package.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 r=mod.audit({'reports':list(scope.values()),'documents':data['documents']},base,require_supplements=False);errors+=r['errors'];sources.update(r['source_files'])
 by={rid:[] for rid in scope}
 for a in data['attempts']:
  rid=a.get('report_id')
  if rid not in scope or a.get('record_id')!=scope.get(rid,{}).get('record_id'):fail('ATTEMPT_ID_MISMATCH',str(rid));continue
  by[rid].append(a)
  if not all(a.get(k) for k in ['attempt_id','locator','attempted_at_utc','actor_id','result']):fail('ATTEMPT_EVIDENCE_INCOMPLETE',rid)
  if a.get('result') in {'retrieved','retrieved_partial'} and not a.get('local_file_path'):fail('DOWNLOAD_NOT_ID_LINKED',rid)
  if a.get('local_file_path'):
   match=[d for d in docs.values() if (base/d.get('path','')).resolve()==(base/a['local_file_path']).resolve()]
   if len(match)!=1 or match[0].get('report_id')!=rid or match[0].get('record_id')!=a['record_id'] or match[0].get('sha256')!=a.get('local_file_sha256'):fail('DOWNLOAD_NOT_ID_LINKED',rid)
 for rid,aa in by.items():
  aa=sorted(aa,key=lambda a:a.get('attempt_number',0))
  if not aa or [a.get('attempt_number') for a in aa]!=list(range(1,len(aa)+1)):fail('RETRIEVAL_COVERAGE_OR_SEQUENCE_MISSING',rid);continue
  first=aa[0]
  host=urlparse(first.get('pubmed_record_url') or first.get('locator','')).hostname or ''
  if not (host=='ncbi.nlm.nih.gov' or host.endswith('.ncbi.nlm.nih.gov')):fail('PUBMED_LOCATOR_NOT_SUPPORTED',rid)
  if first.get('route')!='pubmed_pmc':fail('PUBMED_NOT_CHECKED_FIRST',rid)
  if not first.get('locator') or not isinstance(first.get('fulltext_links'),list) or not first.get('checked_scope'):fail('PUBMED_FULLTEXT_OPTIONS_UNDOCUMENTED',rid)
  got_via_pubmed=any(a.get('route')=='pubmed_pmc' and a.get('result')=='retrieved' for a in aa)
  publisher=next((i for i,a in enumerate(aa) if a.get('route')=='publisher'),None)
  if not got_via_pubmed:
   if publisher is None:fail('PUBLISHER_FALLBACK_MISSING',rid)
   elif any(a.get('route') not in {'pubmed_pmc','publisher'} for a in aa[:publisher]):fail('PUBLISHER_FALLBACK_NOT_PRIORITIZED',rid)
  main=[d for d in docs.values() if d.get('report_id')==rid and d.get('role')=='main']
  expected=scope[rid].get('expected_identity',{})
  if not expected:fail('CANDIDATE_IDENTITY_MISSING',rid)
  for d in main:
   if d.get('expected_identity')!=expected:fail('DOCUMENT_EXPECTED_IDENTITY_NOT_FROZEN',rid)
 seen=set()
 for d in data['decisions']:
  rid=d.get('report_id');c=scope.get(rid,{})
  if not c or rid in seen or d.get('record_id')!=c.get('record_id'):fail('FULLTEXT_CANDIDATE_SCOPE_MISMATCH',str(rid))
  seen.add(rid)
  if c.get('duplicate_of_report_id') and d.get('decision')!='link_only':fail('DUPLICATE_REQUIRES_LINK_ONLY',str(rid))
  if d.get('decision')=='citation_context':fail('CITATION_CONTEXT_NOT_PRIMARY_DISPOSITION',str(rid))
  if d.get('decision') in {'include','exclude','link_only'}:
   doc=docs.get(d.get('document_id'),{})
   if doc.get('use_status')=='quarantined' or doc.get('report_id')!=rid or doc.get('role')!='main' or str((base/doc.get('path','')).resolve())!=str((base/d.get('source_document_path','')).resolve()) or d.get('source_document_sha256')!=doc.get('sha256'):fail('FULLTEXT_DOCUMENT_ID_MISMATCH',str(rid))
   if doc.get('content_status')!='full_report':fail('FINAL_REQUIRES_FULL_CONTENT',str(rid))
   if not d.get('fulltext_review_completed') or not d.get('sections_reviewed'):fail('FULLTEXT_NOT_REVIEWED',str(rid))
  else:
   if d.get('decision')!='unresolved':fail('INVALID_PRIMARY_DISPOSITION',str(rid))
   if not d.get('rationale'):fail('UNRESOLVED_WITHOUT_REASON',str(rid))
 if seen!=set(scope):fail('FROZEN_CANDIDATES_NOT_ACCOUNTED',detail=','.join(sorted(set(scope)-seen)))
 if not scope:fail('EMPTY_RETRIEVAL_SCOPE')
 return {'passed':not errors,'errors':errors,'candidate_reports':len(scope),'source_files':sources,'decisions_sha256':manifest.get('decisions',{}).get('sha256'),'scope':'Structural route, identity and coverage audit; source reading and scientific judgments remain reviewer responsibilities.'}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 try:
  r=audit(json.loads(Path(a.manifest).read_text()),Path(a.manifest).resolve().parent);Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2));return 0 if r['passed'] else 2
 except (OSError,ValueError,KeyError,TypeError) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':raise SystemExit(main())
