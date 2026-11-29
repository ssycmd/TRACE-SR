#!/usr/bin/env python3
"""Prepare verbatim reference searches; write ID results to an Excel-readable ledger."""
import argparse,csv,hashlib,json,re
from pathlib import Path

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return [json.loads(s) for s in Path(p).read_text().splitlines() if s.strip()]
def prepare(rows):
 seen=set();out=[]
 for r in rows:
  if not all(r.get(k) for k in ['citation_id','source_record_id','source_report_id','source_path','source_sha256','source_location','reference_text']) or r['citation_id'] in seen:raise ValueError('unique citation ID, parent source and verbatim reference required')
  if not Path(r['source_path']).is_file() or sha(r['source_path'])!=r['source_sha256']:raise ValueError('reference source hash invalid')
  seen.add(r['citation_id']);out.append({**r,'search_query':r['reference_text'],'status':'pending_lookup'})
 return out

def reconcile(queries,results):
 by={r['citation_id']:r for r in queries};seen=set();out=[]
 for r in results:
  i=r.get('citation_id')
  if i not in by or i in seen:raise ValueError('unknown/duplicate citation resolution')
  seen.add(i);q=by[i];status=r.get('status')
  if status not in {'matched','ambiguous','not_found','pending'}:raise ValueError('invalid lookup status')
  if status=='matched' and (not all(r.get(k) for k in ['title','authors','match_basis','locator','searched_at','checked_by']) or not (r.get('doi') or r.get('pmid') or r.get('accession_id'))):raise ValueError('matched reference needs checked bibliographic identity and source locator, not a title guess')
  out.append({**q,**{k:r.get(k,'') for k in ['status','title','authors','year','doi','pmid','accession_id','match_basis','locator','searched_at','checked_by','candidate_record_id','note']},'eligibility':'not_assessed','discovery_method':'reference_list'})
 for i,q in by.items():
  if i not in seen:out.append({**q,'status':'pending','eligibility':'not_assessed','discovery_method':'reference_list'})
 return out

def main():
 p=argparse.ArgumentParser(description=__doc__);q=p.add_subparsers(dest='cmd',required=True)
 a=q.add_parser('prepare');a.add_argument('--references',required=True);a.add_argument('--output',required=True)
 a=q.add_parser('record');a.add_argument('--queries',required=True);a.add_argument('--results',required=True);a.add_argument('--out-dir',required=True)
 a=p.parse_args()
 try:
  if a.cmd=='prepare':Path(a.output).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in prepare(load(a.references))));return 0
  out=Path(a.out_dir)
  if out.exists():raise ValueError('new versioned output directory required')
  rr=reconcile(prepare(load(a.queries)),load(a.results));out.mkdir(parents=True)
  cols=['citation_id','source_record_id','source_report_id','source_path','source_sha256','source_location','reference_text','search_query','status','title','authors','year','doi','pmid','accession_id','match_basis','locator','searched_at','checked_by','candidate_record_id','eligibility','discovery_method','note']
  with (out/'reference-lookup.csv').open('w',encoding='utf-8-sig',newline='') as f:
   w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader()
   for r in rr:w.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v) for k,v in r.items()})
  (out/'reference-lookup.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rr))
  (out/'manifest.json').write_text(json.dumps({'queries_sha256':sha(a.queries),'results_sha256':sha(a.results),'rows':len(rr),'not_automatic_inclusion':True},indent=2)+'\n');return 0
 except (OSError,ValueError,KeyError,TypeError) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':raise SystemExit(main())
