#!/usr/bin/env python3
"""Behavioral tests use explicitly synthetic publications and human test attestations."""
import copy,importlib.util,json,tempfile,unittest,subprocess,sys,shutil
from pathlib import Path
from stage45_fixtures import package as source_package_fixture
S=Path(__file__).parents[1]/'scripts'
def mod(n):
 spec=importlib.util.spec_from_file_location('test_'+n,S/(n+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
w=mod('stage56_workflow');r=mod('run_pairwise');v=mod('validate_pairwise')

class Stage56Tests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name);self.root=self.p/'workflow';self.source=self.p/'synthetic-publication.txt';self.source.write_text('Synthetic source only. Treatment10/100 and control20/100. Randomized and blinded.')
  self.up=self.p/'upstream.txt';self.up.write_text('frozen Stage1-4 fixture');self.um=self.p/'upstream-manifest.json';w.write(self.um,{str(self.up):w.sha(self.up)});w.init(self.root,'simulation',self.um)
 def tearDown(self):self.t.cleanup()
 def art(self,i,k,obj):
  f=self.p/(i+'.json');w.write(f,obj);w.register(self.root,i,k,f);return f
 def batch(self,*ids):return w.decide(self.root,{'kind':'batch_acceptance','artifact_ids':list(ids),'reviewer':'Synthetic PI','at':'2026-10-31','statement':'Unit-test acceptance; not a real human study review'})
 def basic(self):
  self.art('extract','extraction',[{'extraction_id':'X','data_type':'binary','analysis_ready':False}])
  src={'path':str(self.source),'sha256':w.sha(self.source),'location':'synthetic methods','quote':'Randomized and blinded.'}
  self.art('rob','appraisal',{'profiles':[{'profile_id':'R','study_id':'SYN01','outcome_id':'AE','population':'synthetic','time_window':'30days','tool':'RoB2','tool_version':'2019','tool_variant':'parallel_assignment','signalling_questions':[{'id':str(a)+'.'+str(b),'answer':'NI','rationale':'Synthetic fixture-only question; not a scientific assessment'} for a,nn in [(1,3),(2,7),(3,4),(4,5),(5,3)] for b in range(1,nn+1)],'domains':[{'domain':d,'judgment':'some concerns','rationale':'Synthetic rationale; explicit uncertainty','sources':[src]} for d in ['D1','D2','D3','D4','D5']],'overall':'some concerns'}]})
  self.art('plan','analysis_plan',{'analysis_id':'AE','synthesis':'none'});self.batch('extract','rob','plan')
  self.art('sources-basic','source_package',source_package_fixture([('SYN01',self.source)]))
  w.decide(self.root,{'kind':'additional_methods','choice':'no','reviewer':'Synthetic PI','at':'2026-11-01','statement':'Explicit synthetic fixture decision: no external advanced method requested'})
 def grade_narrative(self,assessable=True):
  ps={'profile_id':'G','outcome_id':'AE','population':'synthetic','time_window':'30days','analysis_population':'ITT','status':'assessed' if assessable else 'not_assessable'}
  if assessable:ps.update(starting_certainty='high_RCT',imprecision_basis={'timing':'not_defined','rationale':'Narrative synthetic fixture'},domains={d:{'downgrade':0,'rationale':'Explicit synthetic judgment, not automatic scoring'} for d in w.DOMAINS},certainty='high',effect_source={'kind':'narrative','artifact_id':'extract','location':'rowX','reason':'SR-only fixture; no pooled effect'})
  else:ps.update(reason='No compatible comparative data',certainty=None)
  self.art('grade','grade',{'profiles':[ps]});self.batch('grade');return ps
 def test_default_batch_mode_and_order(self):
  s=w.current(self.root);self.assertEqual(s['review_mode'],'batch_default_guided_on_request');self.assertEqual(s['order'],w.ORDER)
 def test_batch_does_not_verify_or_authorize(self):
  self.basic();s=w.current(self.root);self.assertEqual(s['status']['source_verified_cells'],0);self.assertFalse(s['status']['calculation_allowed']);self.assertFalse(s['status']['analysis_ready'])
 def test_batch_cannot_smuggle_attestation(self):
  self.art('extract','extraction',[])
  with self.assertRaises(ValueError):w.decide(self.root,{'kind':'batch_acceptance','artifact_ids':['extract'],'reviewer':'Test','at':'2026-10-31','statement':'Accept','attests_values':True})
 def test_skip_appraisal_blocks_analysis(self):
  self.art('extract','extraction',[]);self.batch('extract')
  with self.assertRaises(ValueError):w.no_analysis(self.root,'No data')
 def test_no_analysis_reason_and_handoff(self):
  self.basic();a=w.no_analysis(self.root,'Incompatible definitions','NMA');self.assertTrue(a['external_handoff']);self.assertFalse(w.current(self.root)['status']['analysis_ready'])
 def test_blank_no_analysis_reason_blocks(self):
  self.basic()
  with self.assertRaises(ValueError):w.no_analysis(self.root,'')
 def test_grade_before_analysis_blocks(self):
  self.basic();self.grade_narrative()
  with self.assertRaises(ValueError):w.sof(self.root)
 def test_sr_only_grade_and_sof(self):
  self.basic();w.no_analysis(self.root,'No compatible common definition');self.grade_narrative();x=w.sof(self.root);self.assertEqual(x['profiles'],1);self.assertTrue(Path(x['directory'],'summary-of-findings.html').is_file())
 def test_unknown_grade_is_not_low(self):
  self.basic();w.no_analysis(self.root,'Data missing');self.grade_narrative(False);w.sof(self.root);s=w.current(self.root);p=w.read(Path(s['sof']['directory'])/'summary-of-findings.json')['profiles'][0];self.assertIsNone(p['certainty'])
 def test_wrong_grade_downgrades_block(self):
  self.basic();w.no_analysis(self.root,'No common estimate');g=self.grade_narrative();g['certainty']='low';self.art('grade2','grade',{'profiles':[g]});self.batch('grade2')
  with self.assertRaises(ValueError):w.sof(self.root)
 def test_simulation_gate5_needs_no_fake_signatures(self):
  w.decide(self.root,{'kind':'gate5','reviewer':'Synthetic PI','at':'2026-10-31','statement':'Simulation transition only'});s=w.current(self.root);self.assertEqual(s['status']['gate5_status'],'simulation_approved');self.assertFalse(s['status']['formal_gate5_frozen']);self.assertFalse(s['status']['analysis_ready']);self.assertEqual(s['status']['next_action'],'checklist')
 def test_explicit_gate_decision_required(self):
  self.basic()
  with self.assertRaises(ValueError):w.freeze(self.root)
 def test_production_gate5_blocks_missing_inputs(self):
  s=w.current(self.root);s['mode']='production';w.save(self.root,s)
  with self.assertRaises(ValueError):w.decide(self.root,{'kind':'gate5','reviewer':'Synthetic PI','at':'2026-10-31','statement':'Not enough for real freeze'})
 def test_unknown_source_confirmation_rejected(self):
  f=self.p/'p.jsonl';w.jsonl(f,[{'extraction_id':'N'}]);w.register(self.root,'prov','provenance',f)
  with self.assertRaises(ValueError):w.decide(self.root,{'kind':'source_confirmation','reviewer':'Synthetic PI','at':'2026-10-31','statement':'Test','cell_ids':['UNKNOWN'],'attests_values':True,'attests_quotes':True})
 def test_confirmation_requires_both_attestations(self):
  f=self.p/'p.jsonl';w.jsonl(f,[{'extraction_id':'N'}]);w.register(self.root,'prov','provenance',f)
  with self.assertRaises(ValueError):w.decide(self.root,{'kind':'source_confirmation','reviewer':'Synthetic PI','at':'2026-10-31','statement':'Only accept AI','cell_ids':['N'],'attests_values':True})
 def test_confirmation_updates_only_verified_scope(self):
  f=self.p/'p.jsonl';w.jsonl(f,[{'extraction_id':'N1'},{'extraction_id':'N2'}]);w.register(self.root,'prov','provenance',f);w.decide(self.root,{'kind':'source_confirmation','reviewer':'Synthetic verifier','at':'2026-10-31','statement':'Synthetic fixture only','cell_ids':['N1'],'attests_values':True,'attests_quotes':True});self.assertEqual(w.current(self.root)['status']['source_verified_cell_ids'],['N1'])
 def test_stale_artifact_blocks_and_revokes_ready_projection(self):
  self.basic();(self.p/'extract.json').write_text('[]')
  with self.assertRaises(ValueError):w.no_analysis(self.root,'No data')
  s=w.current(self.root);w.save(self.root,s);self.assertEqual(w.current(self.root)['status']['next_action'],'repair_stale_inputs_or_outputs')
 def test_upstream_change_detected(self):
  self.up.write_text('changed');s=w.current(self.root);self.assertTrue(w.check_fresh(s))
 def test_reinitialization_blocked(self):
  with self.assertRaises(ValueError):w.init(self.root,'simulation')
 def test_empty_appraisal_rejected(self):
  with self.assertRaises(ValueError):self.art('rob','appraisal',{'profiles':[]})
 def test_no_analysis_stage6_export_keeps_gaps(self):
  self.basic();w.no_analysis(self.root,'No compatible outcomes');self.grade_narrative(False);w.sof(self.root)
  profile=self.p/'reporting';mod('reporting_toolkit').init(profile,'intervention','final','none',harms=True);w.register(self.root,'report','reporting',profile)
  w.decide(self.root,{'kind':'gate5','reviewer':'Synthetic PI','at':'2026-10-31','statement':'Simulate Gate5'});w.freeze(self.root);x=w.export(self.root);self.assertFalse(x['reporting_complete']);g=w.read(Path(x['directory'])/'checklists/gaps.json');self.assertTrue(any('PRISMA-Harms' in e for e in g['errors']));self.assertTrue((Path(x['directory'])/'checklists/combined.csv').is_file())
 def test_production_cannot_enter_stage6_before_gate5(self):
  with self.assertRaises(ValueError):w.export(self.root)
 def test_run_source_traceability_review(self):
  # Build a true review-mode fixture, never masquerading as human-verified clinical data.
  self.basic();rows,plan,_,_=v.fixture(self.p/'pair','RR','REML');cells=[]
  plan.update(time_origin='randomization',analysis_id='AE',outcome_id=rows[0]['outcome_id'])
  for row in rows:
   row['report_id']='REPORT-'+row['study_id'];row['source_fields']={};row['source_cell_ids']=[]
   for field in ['treatment_events','treatment_total','control_events','control_total']:
    ident=row['study_id']+'-'+field;row['source_fields'][field]=ident;row['source_cell_ids'].append(ident);arm=row['treatment'] if field.startswith('treatment') else row['control'];src=self.p/'pair'/row['source']['path'];val=row[field];pop=row['analysis_population'];check={'status':'reported','path':str(src),'sha256':w.sha(src),'location':'synthetic Table1' if field.endswith('total') else 'synthetic outcome table','population':pop,'source_role':'publication_main','quote':row['source']['quote'],'value':val}
    cells.append({'extraction_id':ident,'quantity':'participants' if field.endswith('total') else 'events','definition':field,'selected_value':val,'population':pop,'cohort_id':row['study_id'],'time_window':row['time_window'],'unit':'patients','source_role':'publication_main','publication_available':True,'set_role':'arm','coverage':[arm],'analysis_ready':False,'text_check':check,'table_check':{**check,'table_identity':'Table 1' if field.endswith('total') else 'Outcome table'}})
  for row in rows:row['source']['path']=str((self.p/'pair'/row['source']['path']).resolve())
  self.art('plan2','analysis_plan',plan);pi=self.p/'input.jsonl';w.jsonl(pi,rows);pv=self.p/'prov.jsonl';w.jsonl(pv,cells);w.register(self.root,'input','analysis_input',pi);w.register(self.root,'prov','provenance',pv);self.batch('extract','rob','plan2');w.decide(self.root,{'kind':'calculation_authorization','analysis_plan_id':'plan2','reviewer':'Synthetic PI','at':'2026-10-31','statement':'Compute test fixture for workflow review','calculation_permission':True});self.art('sources-run','source_package',source_package_fixture([(r['report_id'],Path(r['source']['path'])) for r in rows]));ds=w.prepare_dataset(self.root);self.assertFalse(ds['formal_ready']);self.assertFalse(w.current(self.root)['status']['analysis_ready']);material=w.lines(ds['input']);self.assertFalse(any(x['analysis_ready'] for x in material));self.assertFalse(any(x.get('verified_by') for x in material))
  self.fixture_cells=cells;return ds
 def test_review_and_simulation_use_real_runner_and_forests(self):
  ds=self.test_run_source_traceability_review()
  if not shutil.which('Rscript'):self.skipTest('R runtime not installed; no automatic install')
  result=w.run(self.root);self.assertIn('simulation',result['result']['run_mode']);self.assertTrue(Path(result['directory'],'forest.pdf').is_file());self.assertTrue(Path(result['directory'],'forest.svg').is_file());self.assertFalse(w.current(self.root)['status']['formal_gate5_frozen'])
 def test_confirmed_subset_can_run_production(self):
  self.test_run_source_traceability_review();s=w.current(self.root);s['mode']='production';w.save(self.root,s)
  # Only fixture source IDs receive explicit human-test attestations.
  w.decide(self.root,{'kind':'source_confirmation','reviewer':'Test human fixture only','at':'2026-10-31','statement':'Explicit synthetic test value and quote confirmations','cell_ids':[x['extraction_id'] for x in self.fixture_cells],'attests_values':True,'attests_quotes':True});ds=w.prepare_dataset(self.root);self.assertTrue(ds['formal_ready'])
  if shutil.which('Rscript'):
   result=w.run(self.root);self.assertEqual(result['result']['run_mode'],'production');self.assertTrue(w.current(self.root)['status']['analysis_ready'])
 def test_authoritative_safety_table_without_fake_narrative(self):
  check={'status':'not_reported','path':str(self.source),'sha256':w.sha(self.source),'location':'narrative','population':'safety','source_role':'publication_main','checked_scope':'Numeric safety N not in prose'};row={'extraction_id':'safetyN','quantity':'participants','definition':'safety armN','selected_value':100,'population':'safety','cohort_id':'SYN01','time_window':'30days','unit':'patients','source_role':'publication_main','publication_available':True,'set_role':'arm','coverage':['active'],'analysis_ready':False,'text_check':check,'table_check':{**check,'location':'Table1 randomizedN','table_identity':'Table 1'},'authoritative_check':{**check,'status':'reported','location':'Table3 safety header','quote':self.source.read_text(),'value':100}}
  a=mod('audit_extraction_provenance').audit([row],self.p);self.assertTrue(a['structural_pass']);self.assertFalse(a['analysis_ready_freeze_allowed'])
  row['authoritative_check']['population']='randomized';self.assertFalse(mod('audit_extraction_provenance').audit([row],self.p)['structural_pass'])

 def test_review_mode_is_not_validation_fixture(self):
  self.test_run_source_traceability_review();s=w.current(self.root);s['mode']='review';w.save(self.root,s);ds=w.prepare_dataset(self.root);pp=w.read(ds['plan']);self.assertEqual(pp['run_mode'],'review');self.assertNotEqual(pp['PI_approval'].get('status'),'validation_only');self.assertFalse(ds['formal_ready'])
 def test_production_without_source_confirmation_blocks(self):
  self.test_run_source_traceability_review();s=w.current(self.root);s['mode']='production';w.save(self.root,s)
  with self.assertRaises(ValueError):w.prepare_dataset(self.root)
 def test_review_wrong_numeric_mapping_blocks(self):
  self.test_run_source_traceability_review();s=w.current(self.root);ds=s['dataset'];rs=w.lines(ds['input']);pp=w.read(ds['plan']);rs[0]['treatment_events']+=1;self.assertFalse(r.validate(rs,pp,self.p)['input_validation_pass'])
 def test_publication_changed_after_calculation_detected(self):
  self.test_run_source_traceability_review();s=w.current(self.root);ap=w.read(s['dataset']['source_audit']);source=Path(next(iter(ap['source_files'])));source.write_text('mutated after audit');self.assertTrue(any('publication changed' in e for e in w.check_fresh(s)))
 def test_new_revision_invalidates_old_dataset(self):
  self.test_run_source_traceability_review();self.art('extract2','extraction',[]);s=w.current(self.root);self.assertIsNone(s['dataset']);self.assertFalse(s['status']['analysis_ready']);self.assertFalse(s['status']['milestones']['extraction'])
 def test_production_full_workflow_to_reporting_and_gate6(self):
  self.test_confirmed_subset_can_run_production();s=w.current(self.root)
  if not s['runs']:self.skipTest('R runtime required for full production integration test')
  runid=next(iter(s['runs']));run=s['runs'][runid];plan=w.read(run['dataset']['plan']);inputs=w.lines(run['dataset']['input']);studies=[v['study_id'] for v in inputs];reports=[v['report_id'] for v in inputs]
  profile={'profile_id':'G-run','outcome_id':plan['outcome_id'],'population':'synthetic','time_window':plan['time_window'],'analysis_population':plan['analysis_population'],'status':'assessed','starting_certainty':'high_RCT','imprecision_basis':{'timing':'not_defined','rationale':'Synthetic fixture only'},'domains':{d:{'downgrade':0,'rationale':'Synthetic fixture assessment only'} for d in w.DOMAINS},'certainty':'high','effect_source':{'kind':'run','run_id':runid}}
  self.art('grade-run','grade',{'profiles':[profile]});self.batch('grade-run');w.decide(self.root,{'kind':'additional_methods','choice':'handoff','methods':['Frequentist random-effects NMA'],'reviewer':'Synthetic PI','at':'2026-11-01','statement':'Synthetic advanced handoff integration test'});w.sof(self.root)
  self.art('handoff','handoff',{'status':'verified_final','reviewer':'Synthetic human fixture','at':'2026-10-31','report_ids':reports,'study_ids':studies,'report_study_links':dict(zip(reports,studies)),'scope':'Synthetic complete corpus'});self.batch('handoff')
  self.assertTrue(w.preflight(self.root)['formal_gate5_ready']);w.decide(self.root,{'kind':'gate5','reviewer':'Synthetic PI','at':'2026-10-31','statement':'Approve verified test fixture'})
  with self.assertRaises(ValueError):w.export(self.root)
  w.freeze(self.root);self.assertTrue(w.current(self.root)['status']['formal_gate5_frozen'])
  rp=self.p/'reporting';tool=mod('reporting_toolkit');tool.init(rp,'intervention','final','pairwise');p=w.read(rp/'profile.json');p.update(selection_status='confirmed',confirmed_by='Synthetic PI',confirmed_at='today');w.write(rp/'profile.json',p)
  # An explicit test-only all-N/A catalog is not a claim of clinical compliance.
  qs=w.read(rp/'checklist.json')
  for q in qs:q.update(status='not_applicable',na_reason='Software fixture only; not a real review',human_verified_by='Synthetic human fixture',human_verified_at='today')
  w.write(rp/'checklist.json',qs);w.register(self.root,'report','reporting',rp)
  k=len(studies);pr={'review_title':'Synthetic workflow validation','databases_registers':{'database_records':k,'register_records':0,'duplicates_removed':0,'automation_removed':0,'other_removed_before_screening':0,'records_screened':k,'records_excluded':0,'reports_sought':k,'reports_not_retrieved':0,'reports_assessed':k,'fulltext_exclusion_reasons':{},'reports_included':k},'other_methods':{'source_counts':{},'reports_sought':0,'reports_not_retrieved':0,'reports_assessed':0,'fulltext_exclusion_reasons':{},'reports_included':0},'total_reports_included':k,'total_studies_included':k};self.art('prisma','prisma',pr)
  result=w.export(self.root);self.assertTrue(Path(result['directory'],'advanced-analysis-handoff/analysis-handoff-plan.json').is_file());self.assertTrue(result['reporting_complete']);self.assertTrue(Path(result['directory'],'prisma/prisma_flow.svg').is_file());w.decide(self.root,{'kind':'gate6','reviewer':'Synthetic PI','at':'2026-10-31','statement':'Accept local fixture delivery'});self.assertEqual(w.current(self.root)['status']['gate6_status'],'PI_accepted_local_delivery')

 def test_multiple_analysis_models_preserve_prior_runs(self):
  self.test_run_source_traceability_review()
  if not shutil.which('Rscript'):self.skipTest('R required')
  first=w.run(self.root);s=w.current(self.root);plan=w.read(s['dataset']['plan']);plan['analysis_id']='AE-FE-sensitivity';plan['method']='FE';self.art('planFE','analysis_plan',plan)
  original_input=Path(w.artifact(w.current(self.root),'input')['path']);w.register(self.root,'inputFE','analysis_input',original_input);self.batch('planFE');w.decide(self.root,{'kind':'calculation_authorization','analysis_plan_id':'planFE','calculation_permission':True,'reviewer':'Synthetic PI','at':'2026-10-31','statement':'Compute declared FE sensitivity fixture'});second=w.run(self.root);s=w.current(self.root);self.assertIn(first['run_id'],s['runs']);self.assertIn(second['run_id'],s['runs']);self.assertEqual(len(s['runs']),2)
 def test_multiple_SR_only_outcomes_keep_nonanalysis_reasons(self):
  self.basic();w.no_analysis(self.root,'Incompatible AE definitions');self.art('plan2','analysis_plan',{'analysis_id':'MACE','synthesis':'none'});self.batch('plan2');w.no_analysis(self.root,'No compatible MACE');self.assertEqual(len(w.current(self.root)['no_analyses']),2)
 def test_artifact_id_path_traversal_rejected(self):
  safe=self.p/'safe.json';w.write(safe,[])
  with self.assertRaises(ValueError):w.register(self.root,'../escape','extraction',safe)
 def test_invalid_timestamp_rejected(self):
  self.art('extract','extraction',[])
  with self.assertRaises(ValueError):w.decide(self.root,{'kind':'batch_acceptance','artifact_ids':['extract'],'reviewer':'Synthetic PI','at':'someday','statement':'Invalid date fixture'})
 def test_occurrence_counts_not_binary_patients(self):
  self.test_run_source_traceability_review();s=w.current(self.root);rs=w.lines(s['dataset']['input']);plan=w.read(s['dataset']['plan']);plan['unit']='event_occurrences'
  for row in rs:row['unit']='event_occurrences'
  self.assertFalse(r.validate(rs,plan,self.p)['input_validation_pass'])
 def test_five_domain_labels_do_not_masquerade_as_complete_RoB(self):
  self.basic();obj=w.read(self.p/'rob.json');obj['profiles'][0]['signalling_questions']=[]
  with self.assertRaises(ValueError):self.art('rob-incomplete','appraisal',obj)

 def test_frozen_snapshot_mutation_detected(self):
  w.decide(self.root,{'kind':'gate5','reviewer':'Synthetic PI','at':'2026-10-31','statement':'Simulation only'});folder=w.freeze(self.root);(Path(folder)/'manifest.json').write_text('{}');self.assertTrue(any('manifest changed' in x for x in w.check_fresh(w.current(self.root))))

 def test_single_study_effect_is_integrated_not_fake_MA(self):
  self.test_run_source_traceability_review();s=w.current(self.root);plan=w.read(s['dataset']['plan']);plan.update(analysis_id='AE-single',analysis_kind='single_study',method='FE');self.art('planSingle','analysis_plan',plan);original=w.lines(w.artifact(w.current(self.root),'input')['path'])[0];one=self.p/'one.jsonl';w.jsonl(one,[original]);w.register(self.root,'inputSingle','analysis_input',one);self.batch('planSingle');w.decide(self.root,{'kind':'calculation_authorization','analysis_plan_id':'planSingle','calculation_permission':True,'reviewer':'Synthetic PI','at':'2026-10-31','statement':'Single-study effect fixture only, not MA'})
  # Verify only selected cells; unrelated master cells remain unconfirmed.
  ss=w.current(self.root);ss['mode']='production';w.save(self.root,ss);w.decide(self.root,{'kind':'source_confirmation','reviewer':'Synthetic human fixture','at':'2026-10-31','statement':'Only selected numeric source cells checked in fixture','attests_values':True,'attests_quotes':True,'cell_ids':original['source_cell_ids']});ds=w.prepare_dataset(self.root);self.assertTrue(ds['formal_ready']);self.assertEqual(len(w.lines(ds['input'])),1)
  if not shutil.which('Rscript'):self.skipTest('R required for single-effect computation')
  result=w.run(self.root);self.assertEqual(result['result']['analysis_kind'],'single_study');self.assertFalse(result['result']['heterogeneity_assessed']);self.assertEqual(result['result']['result']['k'],1);expected=(original['treatment_events']/original['treatment_total'])/(original['control_events']/original['control_total']);self.assertAlmostEqual(result['result']['result']['estimate'],expected,places=12);self.assertNotIn('pooled',Path(result['directory'],'forest.svg').read_text())

if __name__=='__main__':unittest.main()
