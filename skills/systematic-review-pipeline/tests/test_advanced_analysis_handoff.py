#!/usr/bin/env python3
"""Synthetic method-choice, integrity and handoff integration regression tests."""
import importlib.util,json,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('fixtures',Path(__file__).with_name('test_stage56_workflow.py'));fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture);w=fixture.w
class AdditionalMethodTests(unittest.TestCase):
 setUp=fixture.Stage56Tests.setUp
 tearDown=fixture.Stage56Tests.tearDown
 art=fixture.Stage56Tests.art
 batch=fixture.Stage56Tests.batch
 basic=fixture.Stage56Tests.basic
 grade_narrative=fixture.Stage56Tests.grade_narrative
 def choice(self,choice='handoff',methods=None,**extra):
  d={'kind':'additional_methods','choice':choice,'methods':methods if methods is not None else ['Frequentist random-effects NMA with OR and P-score'],'reviewer':'Synthetic PI','at':'2026-11-01','statement':'Synthetic requested scope',**extra}
  return w.decide(self.root,d)
 def pending(self):
  self.basic();s=w.current(self.root);s['decisions']=[d for d in s['decisions'] if d['kind']!='additional_methods'];w.save(self.root,s)
 def test_silence_not_decline(self):
  self.pending();self.assertEqual(w.current(self.root)['additional_methods']['status'],'awaiting_PI_response');self.assertIsNone(w.method_choice(w.current(self.root)))
 def test_basic_nonanalysis_without_answer(self):
  self.pending();w.no_analysis(self.root,'No compatible data');self.assertEqual(w.current(self.root)['status']['next_action'],'additional_methods')
 def test_final_sof_needs_answer(self):
  self.pending();w.no_analysis(self.root,'No data');self.grade_narrative()
  with self.assertRaises(ValueError):w.sof(self.root)
 def test_deferral_visible_and_allows_current_sof(self):
  self.pending();self.choice('deferred',[],defer_reason='PI will decide later');w.no_analysis(self.root,'No common definition');self.grade_narrative();w.sof(self.root);self.assertEqual(w.current(self.root)['additional_methods']['status'],'deferred')
 def test_deferral_needs_reason(self):
  self.basic()
  with self.assertRaises(ValueError):self.choice('deferred',[])
 def test_handoff_needs_named_method(self):
  self.basic()
  with self.assertRaises(ValueError):self.choice('handoff',[])
 def test_no_does_not_create_plan(self):
  self.basic();self.choice('no',[]);self.assertIsNone(w.current(self.root)['advanced_handoff'])
 def test_nma_has_collection_tools_assumptions_outputs(self):
  self.basic();r=self.choice();p=Path(r['handoff']['directory']);o=w.read(p/'analysis-handoff-plan.json');m=o['methods'][0]
  self.assertEqual(m['family'],'NMA');self.assertTrue({'network_nodes','transitivity','ranking'}<={x['field'] for x in m['extra_information']});self.assertTrue(m['candidate_tools'] and m['model_to_agree'] and m['requested_outputs']);self.assertFalse(o['advanced_analysis_executed']);self.assertEqual(len(list(p.iterdir())),5);self.assertEqual(w.check_fresh(w.current(self.root)),[])
 def test_ipd_is_distinct_and_no_access_claim(self):
  self.basic();r=self.choice(methods=['IPD MA']);o=w.read(Path(r['handoff']['directory'])/'analysis-handoff-plan.json');fields={x['field'] for x in o['methods'][0]['extra_information']};self.assertIn('participant_access',fields);self.assertNotIn('network_nodes',fields);self.assertEqual(o['handoff_receipt'],'not_sent_or_acknowledged')
 def test_custom_has_open_specification(self):
  self.basic();r=self.choice(methods=['Novel custom method']);o=w.read(Path(r['handoff']['directory'])/'analysis-handoff-plan.json');self.assertEqual(o['methods'][0]['family'],'custom');self.assertIn('method_specification',{x['field'] for x in o['methods'][0]['extra_information']})
 def test_revised_input_invalidates_handoff(self):
  self.basic();r=self.choice();old=Path(r['handoff']['directory']);self.art('newplan','analysis_plan',{'analysis_id':'AE','synthesis':'none','amendment':'changed'});s=w.current(self.root);self.assertIsNone(w.method_choice(s));self.assertIsNone(s['advanced_handoff']);self.assertTrue(old.is_dir())
 def test_tampered_handoff_detected(self):
  self.basic();r=self.choice();Path(r['handoff']['directory'],'analysis-handoff-plan.md').write_text('changed');self.assertTrue(any('advanced_handoff' in e for e in w.check_fresh(w.current(self.root))))
 def test_choice_not_source_or_calculation_permission(self):
  self.basic();self.choice();s=w.current(self.root);self.assertEqual(s['status']['source_verified_cells'],0);self.assertFalse(s['status']['calculation_allowed'])
 def test_refreshed_choice_new_immutable_files(self):
  self.basic();a=self.choice();b=self.choice(methods=['NMA','IPD']);self.assertNotEqual(a['handoff']['directory'],b['handoff']['directory']);self.assertTrue(Path(a['handoff']['directory']).exists())
 def test_feasibility_memo_is_first_required_deliverable(self):
  self.basic();r=self.choice();p=Path(r['handoff']['directory']);m=w.read(p/'feasibility-memorandum.json');self.assertTrue(m['required_first_deliverable']);self.assertEqual(m['conclusion'],'not_assessed');self.assertFalse(m['advanced_execution_authorized']);self.assertTrue((p/'feasibility-memorandum.md').is_file());self.assertIn('do_not_proceed',m['permitted_conclusions'])
 def test_memo_includes_two_node_and_no_forced_split_boundary(self):
  self.basic();r=self.choice();m=w.read(Path(r['handoff']['directory'])/'feasibility-memorandum.json');text=' '.join(m['assessment_requirements']);self.assertIn('two-node',text);self.assertIn('manufacture nodes',text);self.assertIsNone(m['review']['PI'])
if __name__=='__main__':unittest.main()
