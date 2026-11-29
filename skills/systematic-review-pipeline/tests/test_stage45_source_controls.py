#!/usr/bin/env python3
"""Synthetic positive and negative tests for the six requested Stage4/5 changes."""
import copy,importlib.util,json,tempfile,unittest,subprocess,sys
from pathlib import Path
from stage45_fixtures import package,coverage,sha
S=Path(__file__).parents[1]/'scripts'
def mod(n):
 spec=importlib.util.spec_from_file_location(n,S/(n+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
sp=mod('audit_source_package');cov=mod('audit_stage4_coverage');ref=mod('reference_lookup')
class Controls(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name);self.f=self.p/'main.txt';self.f.write_text('Synthetic report main text. No supplements supplied.');self.pkg=package([('P1',self.f)])
 def tearDown(self):self.t.cleanup()
 def errors(self,obj=None):return {e['code'] for e in sp.audit(obj or self.pkg,self.p)['errors']}
 def fixture(self):
  row={'record_id':'R1','report_id':'P1','source_document_path':str(self.f),'source_document_sha256':sha(self.f),'decision':'exclude','rationale':'Synthetic protocol rule exclusion'}
  f=coverage(self.p,row,self.f);self.man=json.loads(f.read_text());return self.man
 def change(self,key,fn):
  f=Path(self.man[key]['path']);rs=[json.loads(s) for s in f.read_text().splitlines()];fn(rs);f.write_text(''.join(json.dumps(r)+'\n' for r in rs));self.man[key]['sha256']=sha(f)
 def codes(self):return {e['code'] for e in cov.audit(self.man,self.p)['errors']}
 def test_document_and_documented_absence_pass(self):self.assertEqual(self.errors(),set())
 def test_no_supplement_search_blocks(self):self.pkg['supplement_reviews']=[];self.assertIn('REPORTS_WITHOUT_SUPPLEMENT_REVIEW',self.errors())
 def test_main_only_search_blocks(self):self.pkg['supplement_reviews'][0]['search_checks'].pop();self.assertIn('SUPPLEMENT_SEARCH_NOT_COMPLETE',self.errors())
 def test_blocked_not_claimed_absent(self):self.pkg['supplement_reviews'][0]['search_checks'][1]['result']='access_blocked';self.assertIn('UNSUPPORTED_NO_SUPPLEMENT_CLAIM',self.errors())
 def test_download_identity_mismatch(self):self.pkg['documents'][0]['record_id']='WRONG';self.assertIn('DOCUMENT_RECORD_REPORT_MISMATCH',self.errors())
 def test_matching_title_does_not_override_conflicting_doi(self):
  self.pkg['documents'][0]['expected_identity']['doi']='10.1/a';self.pkg['documents'][0]['observed_identity']['doi']='10.1/b';self.assertIn('DOCUMENT_IDENTIFIER_CONFLICT',self.errors())
 def test_filename_or_hash_not_identity(self):self.pkg['documents'][0]['observed_identity']={};self.assertIn('DOCUMENT_IDENTITY_NOT_SUPPORTED',self.errors())
 def test_download_changed_blocks(self):self.f.write_text('changed');self.assertIn('SOURCE_FILE_HASH_INVALID',self.errors())
 def test_login_page_not_full_report(self):self.pkg['documents'][0]['content_status']='login_page';self.assertIn('NOT_A_REVIEWABLE_REPORT',self.errors())
 def test_shared_main_file_cannot_silently_be_distinct_reports(self):
  x=copy.deepcopy(self.pkg['documents'][0]);x.update(document_id='D2',record_id='R2',report_id='P2');self.pkg['reports'].append({'record_id':'R2','report_id':'P2'});self.pkg['documents'].append(x);self.assertIn('SHARED_MAIN_FILE_NEEDS_LINKAGE',self.errors())
 def add_supplement(self,status='reviewed'):
  f=self.p/'sup.txt';f.write_text('Synthetic supplementary table.');d=copy.deepcopy(self.pkg['documents'][0]);d.update(document_id='SUP1',role='supplement',content_status='supplement',path=str(f),sha256=sha(f),parent_document_id=self.pkg['documents'][0]['document_id']);self.pkg['documents'].append(d);s=self.pkg['supplement_reviews'][0];s.update(status='reviewed',discovered=[{'supplement_id':'SUP1','url':'https://example.invalid/supp','document_id':'SUP1','status':status,'sections_reviewed':['Table S1'],'relevance_note':'Synthetic efficacy data','data_action':'No new numeric input without verification','reviewed_by':'Synthetic reviewer','reviewed_at':'2026-11-01'}]);return s
 def test_reviewed_supplement_pass(self):self.add_supplement();self.assertEqual(self.errors(),set())
 def test_supplement_download_is_not_review(self):self.add_supplement('downloaded');self.assertIn('DISCOVERED_SUPPLEMENT_UNREVIEWED',self.errors())
 def test_supplement_parent_wrong(self):self.add_supplement();self.pkg['documents'][1]['parent_document_id']='other';self.assertIn('SUPPLEMENT_PARENT_MISMATCH',self.errors())
 def test_supplement_no_sections_blocks(self):s=self.add_supplement();s['discovered'][0]['sections_reviewed']=[];self.assertIn('SUPPLEMENT_NOT_READ',self.errors())
 def test_explicit_scoped_exception_retains_gap(self):
  s=self.add_supplement('access_blocked');self.pkg['documents'].pop();s['discovered'][0].pop('document_id');s.update(status='PI_exception',exception={'approved_by':'Synthetic PI','approved_at':'2026-11-01','reason':'Access blocked after attempts','impact':'May miss efficacy data','allowed_scope':'narrative_only'});r=sp.audit(self.pkg,self.p);self.assertTrue(r['passed']);self.assertTrue(r['retained_gaps']);self.assertTrue(r['exceptions'])
 def test_empty_package_blocks(self):self.assertFalse(sp.audit({},self.p)['passed'])
 def test_pubmed_then_publisher_and_review_pass(self):self.fixture();self.assertEqual(self.codes(),set())
 def test_publisher_first_blocks(self):self.fixture();self.change('attempts',lambda rs:rs[0].update(route='publisher'));self.assertIn('PUBMED_NOT_CHECKED_FIRST',self.codes())
 def test_pubmed_no_fulltext_requires_publisher(self):self.fixture();self.change('attempts',lambda rs:rs[1].update(route='repository'));self.assertIn('PUBLISHER_FALLBACK_MISSING',self.codes())
 def test_pubmed_links_check_not_just_domain(self):self.fixture();self.change('attempts',lambda rs:rs[0].pop('fulltext_links'));self.assertIn('PUBMED_FULLTEXT_OPTIONS_UNDOCUMENTED',self.codes())
 def test_download_wrong_record_blocks(self):self.fixture();self.change('attempts',lambda rs:rs[1].update(record_id='WRONG'));self.assertIn('ATTEMPT_ID_MISMATCH',self.codes())
 def test_unlisted_download_blocks(self):self.fixture();self.change('attempts',lambda rs:rs[1].update(local_file_path='other.pdf'));self.assertIn('DOWNLOAD_NOT_ID_LINKED',self.codes())
 def test_final_context_disposition_blocks(self):self.fixture();self.change('decisions',lambda rs:rs[0].update(decision='citation_context'));self.assertIn('CITATION_CONTEXT_NOT_PRIMARY_DISPOSITION',self.codes())
 def test_context_tag_does_not_replace_exclusion(self):self.fixture();self.change('decisions',lambda rs:rs[0].update(citation_context_tag=True,citation_context_reason='Useful references'));self.assertEqual(self.codes(),set())
 def test_unread_fulltext_blocks(self):self.fixture();self.change('decisions',lambda rs:rs[0].update(fulltext_review_completed=False));self.assertIn('FULLTEXT_NOT_REVIEWED',self.codes())
 def test_missing_candidate_accounting_blocks(self):self.fixture();self.change('decisions',lambda rs:rs.clear());self.assertIn('FROZEN_CANDIDATES_NOT_ACCOUNTED',self.codes())
 def test_expected_document_identity_bound_to_frozen_candidate(self):self.fixture();self.change('documents',lambda rs:rs[0]['expected_identity'].update(title='Other'));self.assertIn('DOCUMENT_EXPECTED_IDENTITY_NOT_FROZEN',self.codes())
 def test_coverage_manifest_changed_blocks(self):self.fixture();Path(self.man['documents']['path']).write_text('');self.assertIn('INPUT_HASH_INVALID',self.codes())
 def reference(self):return {'citation_id':'C1','source_record_id':'R1','source_report_id':'P1','source_path':str(self.f),'source_sha256':sha(self.f),'source_location':'References 4','reference_text':'Author A. A title with unusual punctuation; 2020;10:1-5. doi:10.1/x'}
 def test_verbatim_reference_query(self):q=ref.prepare([self.reference()]);self.assertEqual(q[0]['search_query'],self.reference()['reference_text'])
 def test_reference_source_parent_preserved(self):q=ref.prepare([self.reference()]);r=ref.reconcile(q,[])[0];self.assertEqual(r['source_record_id'],'R1');self.assertEqual(r['status'],'pending');self.assertEqual(r['eligibility'],'not_assessed')
 def test_reference_matched_ids_not_automatic_include(self):
  q=ref.prepare([self.reference()]);r=ref.reconcile(q,[{'citation_id':'C1','status':'matched','title':'Title','authors':'Author','pmid':'123','doi':'10.1/x','match_basis':'DOI plus title','locator':'https://pubmed.ncbi.nlm.nih.gov/123/','searched_at':'2026-11-01','checked_by':'Synthetic operator'}])[0];self.assertEqual(r['pmid'],'123');self.assertEqual(r['eligibility'],'not_assessed')
 def test_reference_unknown_citation_blocks(self):
  with self.assertRaises(ValueError):ref.reconcile(ref.prepare([self.reference()]),[{'citation_id':'OTHER','status':'pending'}])
 def test_reference_match_needs_id_and_source(self):
  with self.assertRaises(ValueError):ref.reconcile(ref.prepare([self.reference()]),[{'citation_id':'C1','status':'matched'}])
 def test_no_download_path_is_not_registered(self):self.fixture();self.change('attempts',lambda rs:rs[1].pop('local_file_path'));self.assertIn('DOWNLOAD_NOT_ID_LINKED',self.codes())
 def test_controller_missing_package_blocks(self):
  w=mod('stage56_workflow');w.init(self.p/'state','simulation')
  with self.assertRaises(ValueError):w.require_source_package(w.current(self.p/'state'))
 def test_narrative_exception_not_calculation_permission(self):
  w=mod('stage56_workflow');w.init(self.p/'state','simulation');s=self.pkg['supplement_reviews'][0];s.update(status='PI_exception',exception={'approved_by':'Synthetic PI','approved_at':'2026-11-01','reason':'Unresolved access','impact':'Missing material','allowed_scope':'narrative_only'});f=self.p/'package.json';f.write_text(json.dumps(self.pkg));w.register(self.p/'state','sp','source_package',f)
  self.assertTrue(w.require_source_package(w.current(self.p/'state'))['passed'])
  with self.assertRaises(ValueError):w.require_source_package(w.current(self.p/'state'),calculation=True)
 def test_reference_cli_writes_excel_readable_csv(self):
  raw=self.p/'refs.jsonl';raw.write_text(json.dumps(self.reference())+'\n');queries=self.p/'queries.jsonl';self.assertEqual(subprocess.run([sys.executable,str(S/'reference_lookup.py'),'prepare','--references',str(raw),'--output',str(queries)],capture_output=True).returncode,0)
  results=self.p/'found.jsonl';results.write_text(json.dumps({'citation_id':'C1','status':'not_found','locator':'https://example.invalid/search','searched_at':'2026-11-01','checked_by':'Synthetic operator'})+'\n');out=self.p/'lookup';self.assertEqual(subprocess.run([sys.executable,str(S/'reference_lookup.py'),'record','--queries',str(queries),'--results',str(results),'--out-dir',str(out)],capture_output=True).returncode,0);self.assertTrue((out/'reference-lookup.csv').read_bytes().startswith(b'\xef\xbb\xbf'));self.assertIn(self.reference()['reference_text'],(out/'reference-lookup.jsonl').read_text())
 def test_doi_match_does_not_hide_wrong_title(self):
  self.pkg['documents'][0]['expected_identity']['doi']='10.1/a';self.pkg['documents'][0]['observed_identity']['doi']='10.1/a';self.pkg['documents'][0]['observed_identity']['title']='A different paper';self.assertIn('DOCUMENT_TITLE_CONFLICT',self.errors())
 def test_route_label_alone_not_pubmed_check(self):self.fixture();self.change('attempts',lambda rs:rs[0].update(locator='https://unrelated.invalid/'));self.assertIn('PUBMED_LOCATOR_NOT_SUPPORTED',self.codes())
 def test_quarantined_wrong_file_retained_but_not_usable(self):
  d=copy.deepcopy(self.pkg['documents'][0]);f=self.p/'wrong.txt';f.write_text('A wrong document, retained for audit');d.update(document_id='WRONG',path=str(f),sha256=sha(f),use_status='quarantined',quarantine_reason='Wrong paper downloaded');d['observed_identity']['title']='Wrong paper';self.pkg['documents'].append(d);r=sp.audit(self.pkg,self.p);self.assertTrue(r['passed']);self.assertNotIn(str(f.resolve()),r['document_files'])
 def test_partial_file_cannot_support_final_exclusion(self):self.fixture();self.change('documents',lambda rs:rs[0].update(content_status='partial_report'));self.assertIn('FINAL_REQUIRES_FULL_CONTENT',self.codes())
 def test_quarantined_main_cannot_complete_source_review(self):self.pkg['documents'][0].update(use_status='quarantined',quarantine_reason='Wrong source');self.assertIn('SUPPLEMENT_MAIN_ID_MISMATCH',self.errors())
 def test_verified_duplicate_shared_file_allowed_for_linkage(self):
  r={'record_id':'R2','report_id':'P2','duplicate_of_report_id':'P1','linkage_review':{'reviewed_by':'Synthetic human','reviewed_at':'2026-11-01','evidence':'Same DOI and file identity'}};self.pkg['reports'].append(r);d=copy.deepcopy(self.pkg['documents'][0]);d.update(document_id='D2',record_id='R2',report_id='P2');self.pkg['documents'].append(d);result=sp.audit(self.pkg,self.p,require_supplements=False);self.assertTrue(result['passed'])
 def test_supplement_without_embedded_identifiers_uses_verified_parent_link(self):
  self.add_supplement();d=self.pkg['documents'][1];d.update(expected_identity={},observed_identity={},identity_basis='publisher_parent_link',publisher_link_evidence={'snapshot_path':str(self.f),'snapshot_sha256':sha(self.f),'linked_url':d['url'],'locator':'https://example.invalid/article','location':'Synthetic supplement tab','excerpt':'Synthetic linked supplement fixture'});self.assertEqual(self.errors(),set())
 def test_cannot_shrink_stage4_candidate_list(self):self.fixture();self.change('candidates',lambda rs:rs.clear());self.assertIn('FROZEN_STAGE3_INVENTORY_MISMATCH',self.codes())
if __name__=='__main__':unittest.main()
