#!/usr/bin/env python3
import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location('validation',ROOT/'scripts/validate_pairwise.py')
v=importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
r=v.runner

class PairwiseTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.rows,self.plan,self.inp,self.pp=v.fixture(self.root/'fixture','OR','DL')
    def tearDown(self): self.tmp.cleanup()
    def valid(self): return r.validate(self.rows,self.plan,self.root/'fixture')
    def test_synthetic_valid(self): self.assertTrue(self.valid()['input_validation_pass'])
    def test_production_requires_real_verification(self):
        self.plan['run_mode']='production'
        for row in self.rows: row['data_mode']='production'
        self.assertFalse(self.valid()['input_validation_pass'])
    def test_duplicates(self):
        self.rows.append(copy.deepcopy(self.rows[0])); self.assertFalse(self.valid()['input_validation_pass'])
    def test_zero_cells(self):
        self.rows[0]['treatment_events']=0; self.assertFalse(self.valid()['input_validation_pass'])
    def test_negative_count(self):
        self.rows[0]['control_events']=-1; self.assertFalse(self.valid()['input_validation_pass'])
    def test_mixed_time(self):
        self.rows[0]['time_window']='1 year'; self.assertFalse(self.valid()['input_validation_pass'])
    def test_nonRCT(self):
        self.rows[0]['design']='cohort'; self.assertFalse(self.valid()['input_validation_pass'])
    def test_adjusted(self):
        self.rows[0]['adjusted']=True; self.assertFalse(self.valid()['input_validation_pass'])
    def test_source_tamper(self):
        (self.root/'fixture/SYN01.txt').write_text('changed'); self.assertFalse(self.valid()['input_validation_pass'])
    def test_single_study(self):
        self.rows=self.rows[:1]; self.assertFalse(self.valid()['input_validation_pass'])
    def test_unsupported_method(self):
        self.plan['method']='NMA'; self.assertFalse(self.valid()['input_validation_pass'])
    def production_fixture(self):
        self.plan.update(run_mode='production',PI_approval={'approved_by':'Test PI fixture','approved_at':'2026-10-31','statement':'unit test only'})
        cells=[]
        for row in self.rows:
            row.update(data_mode='production',analysis_ready=True,verification_status='human_verified',quote_verification='human_verified',verified_by='Test fixture reviewer',verified_at='2026-10-31')
            row['source_fields']={}; row['source_cell_ids']=[]
            for field in ['treatment_events','treatment_total','control_events','control_total']:
                ident=row['study_id']+'-'+field; row['source_fields'][field]=ident; row['source_cell_ids'].append(ident)
                cells.append(dict(extraction_id=ident,selected_value=row[field],quantity='participants' if field.endswith('total') else 'events',
                    set_role='arm',coverage=[row['treatment'] if field.startswith('treatment') else row['control']],
                    population=row['analysis_population'],cohort_id=row['study_id']))
        source=self.root/'fixture/provenance.jsonl'; source.write_text(''.join(json.dumps(x)+'\n' for x in cells))
        audit=self.root/'fixture/provenance-audit.json'; r.save(audit,{'analysis_ready_freeze_allowed':True,
            'input_path':str(source),'input_sha256':r.sha(source),'ready_cell_ids':[x['extraction_id'] for x in cells],
            'source_files':{str(self.root/'fixture/SYN01.txt'):r.sha(self.root/'fixture/SYN01.txt')}})
        self.plan['provenance_audit']={'path':'provenance-audit.json','sha256':r.sha(audit)}
        return source,audit,cells
    def test_production_number_mapping(self):
        self.production_fixture(); self.assertTrue(self.valid()['input_validation_pass'])
        self.rows[0]['treatment_total']+=1
        self.assertTrue(any('numeric value differs' in e for e in self.valid()['errors']))
    def test_overall_cannot_supply_arm_total(self):
        source,audit,cells=self.production_fixture(); cells[1]['set_role']='overall'; cells[1]['coverage']=['A','B']
        source.write_text(''.join(json.dumps(x)+'\n' for x in cells)); a=r.read(audit); a['input_sha256']=r.sha(source); r.save(audit,a)
        self.plan['provenance_audit']['sha256']=r.sha(audit)
        self.assertTrue(any('wrong quantity/arm/overall' in e for e in self.valid()['errors']))
    def test_provenance_changes_invalidate_run(self):
        source,_,_=self.production_fixture(); source.write_text('changed')
        # A stale file must be rejected before JSON parsing or computation.
        self.assertFalse(self.valid()['input_validation_pass'])
    def test_actual_computation(self):
        import shutil,subprocess
        if not shutil.which('Rscript'): self.skipTest('optional R runtime absent')
        probe=subprocess.run(['Rscript','-e','quit(status=if(requireNamespace("metafor",quietly=TRUE)) 0 else 1)'],capture_output=True)
        if probe.returncode: self.skipTest('optional metafor runtime absent')
        out=self.root/'output'; self.assertEqual(r.execute(self.inp,self.pp,out,self.root/'fixture'),0)
        got=r.read(out/'results.json')['result']; pair=[v.individual(row,'OR') for row in self.rows]
        expected=v.independent_pool([x[0] for x in pair],[x[1] for x in pair],'DL')
        self.assertAlmostEqual(got['estimate_analysis'],expected['estimate_analysis'],places=10)
        self.assertTrue((out/'forest.pdf').is_file()); self.assertTrue((out/'forest.svg').is_file())
        self.assertFalse(r.read(out/'results.json')['human_gate5_approved_by_runner'])
        with self.assertRaises(ValueError): r.execute(self.inp,self.pp,out,self.root/'fixture')

if __name__=='__main__': unittest.main()
