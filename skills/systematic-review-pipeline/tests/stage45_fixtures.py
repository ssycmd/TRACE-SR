"""Explicitly synthetic ledger fixtures, never real source confirmations."""
import hashlib,json
from pathlib import Path

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def package(reports):
 obj={'reports':[],'documents':[],'supplement_reviews':[]}
 for rid,path in reports:
  path=Path(path).resolve();rec='REC-'+rid;did='DOC-'+rid
  identity={'title':'Synthetic source '+rid,'first_author':'Fixture','year':'2026'}
  obj['reports'].append({'report_id':rid,'record_id':rec})
  obj['documents'].append({'document_id':did,'record_id':rec,'report_id':rid,'role':'main','path':str(path),'sha256':sha(path),'url':'https://example.invalid/'+rid,'expected_identity':identity,'observed_identity':dict(identity),'identity_evidence':{'location':'synthetic fixture','excerpt':'Synthetic metadata; not clinical validation'},'checked_by':'Synthetic fixture reviewer','checked_at':'2026-11-01','content_status':'full_report'})
  checks=[{'route':route,'locator':'https://example.invalid/'+rid,'checked_scope':'Synthetic fixture source and supplement tab checked; no real browser claim','checked_by':'Synthetic fixture reviewer','checked_at':'2026-11-01','snapshot_path':str(path),'snapshot_sha256':sha(path),'result':'searched'} for route in ['main_report_mentions','publisher_supplement_section']]
  obj['supplement_reviews'].append({'report_id':rid,'main_document_id':did,'search_checks':checks,'discovered':[],'status':'not_found'})
 return obj

def coverage(folder,row,source):
 folder=Path(folder);pkg=package([(row['report_id'],source)]);pkg['reports'][0].update(record_id=row['record_id'],stage3_decision='retrieve',expected_identity=pkg['documents'][0]['expected_identity']);pkg['documents'][0]['record_id']=row['record_id'];row.update(document_id=pkg['documents'][0]['document_id'],fulltext_review_completed=True,sections_reviewed=['Methods','Results'])
 attempts=[{'attempt_id':'ATT1','record_id':row['record_id'],'report_id':row['report_id'],'attempt_number':1,'route':'pubmed_pmc','locator':'https://pubmed.ncbi.nlm.nih.gov/?term=synthetic','checked_scope':'Synthetic full-text link check','fulltext_links':[],'result':'not_found'}, {'attempt_id':'ATT2','record_id':row['record_id'],'report_id':row['report_id'],'attempt_number':2,'route':'publisher','locator':'https://example.invalid/full','result':'retrieved','local_file_path':str(source),'local_file_sha256':sha(source)}]
 for a in attempts:a.update(attempted_at_utc='2026-11-01T00:00:00Z',actor_id='Synthetic operator')
 data={'stage3_inventory':[{'record_id':row['record_id'],'decision':'retrieve'}],'candidates':pkg['reports'],'attempts':attempts,'documents':pkg['documents'],'decisions':[row]};m={}
 for key,rows in data.items():
  f=folder/(key+'.jsonl');f.write_text(''.join(json.dumps(r)+'\n' for r in rows));m[key]={'path':str(f),'sha256':sha(f)}
 f=folder/'coverage.json';f.write_text(json.dumps(m));return f
