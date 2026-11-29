#!/usr/bin/env python3
import copy
import importlib.util
import tempfile
import unittest
import subprocess
import sys
from pathlib import Path

SPEC=importlib.util.spec_from_file_location('reporting_toolkit',Path(__file__).parents[1]/'scripts/reporting_toolkit.py')
m=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(m)

class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)/'sidecar'
    def tearDown(self): self.tmp.cleanup()
    def init(self,**kwargs): m.init(self.root,'intervention','final','none',**kwargs)
    def confirm(self):
        p=m.read(self.root/'profile.json'); p.update(selection_status='confirmed',confirmed_by='PI test',confirmed_at='2026-10-31'); m.write(self.root/'profile.json',p)
    def complete(self):
        source=self.root/'source.txt'; source.write_text('synthetic source')
        manuscript=self.root/'draft.txt'; manuscript.write_text('synthetic draft')
        rows=m.read(self.root/'checklist.json')
        for r in rows:
            r.update(status='reported',human_verified_by='Human test',human_verified_at='2026-10-31',
                evidence=[{'path':'source.txt','sha256':m.digest(source),'location':'section 1'}],
                manuscript_locations=[{'path':'draft.txt','sha256':m.digest(manuscript),'location':'Methods paragraph 2','document_version':'r1'}])
        m.write(self.root/'checklist.json',rows)
    def statistic(self):
        source=self.root/'source.txt'; source.write_text('Odds ratio 0.8 (95% CI 0.6–1.0)')
        return dict(extraction_id='E1',study_id='S1',report_id='R1',outcome_id='O1',original_measure_label='odds ratio',
            effect_measure='OR',value_origin='reported',scale='ratio',adjusted=False,
            reference_group='placebo',treatment_group='drug',event_definition='recurrence',favorable_direction='lower',
            analysis_population='ITT',time_window='6 months',unit='ratio',missingness='none reported',
            source={'path':'source.txt','sha256':m.digest(source),'location':'Table 2','quote':'Odds ratio 0.8'},
            verification_status='human_verified',reviewer='Human',verified_at='2026-10-31',caveats=[],analysis_ready=True,
            estimate=0.8,ci_lower=0.6,ci_upper=1.0,ci_level=0.95)
    def test_selection(self):
        self.assertEqual(m.select('scoping','final','none'),['PRISMA-ScR','PRISMA-S'])
        self.assertEqual(m.select('intervention','protocol','none'),['PRISMA-P'])
        self.assertIn('PRISMA-NMA',m.select('intervention','final','network'))
        self.assertIn('PRISMA-DTA',m.select('diagnostic','final','none'))
        with self.assertRaises(ValueError): m.init(self.root,'scoping','final','network')
    def test_default_pending(self):
        self.init(); result=m.audit(self.root)
        self.assertFalse(result['structural_pass']); self.assertFalse(result['reporting_complete'])
        self.assertEqual(result['items'],58)
    def test_complete_then_stale(self):
        self.init(); self.confirm(); self.complete()
        self.assertTrue(m.audit(self.root)['reporting_complete'])
        (self.root/'draft.txt').write_text('edited')
        self.assertFalse(m.audit(self.root)['structural_pass'])
    def test_row_deletion_blocked(self):
        self.init(); self.confirm(); self.complete(); rows=m.read(self.root/'checklist.json')
        m.write(self.root/'checklist.json',rows[:-1]); self.assertFalse(m.audit(self.root)['structural_pass'])
    def test_catalog_tamper_blocked(self):
        self.init(); self.confirm(); p=self.root/'catalogs/PRISMA-2020.json'; c=m.read(p); c['items']=[]; m.write(p,c)
        self.assertFalse(m.audit(self.root)['structural_pass'])
    def test_evidence_is_not_reporting(self):
        self.init(); self.confirm(); self.complete(); rows=m.read(self.root/'checklist.json'); rows[0]['manuscript_locations']=[]
        m.write(self.root/'checklist.json',rows); self.assertFalse(m.audit(self.root)['reporting_complete'])
    def test_na_needs_reason(self):
        self.init(); self.confirm(); self.complete(); rows=m.read(self.root/'checklist.json'); rows[0]['status']='not_applicable'
        m.write(self.root/'checklist.json',rows); self.assertFalse(m.audit(self.root)['structural_pass'])
    def test_extension_requires_import(self):
        self.init(ipd=True); self.confirm(); self.complete(); self.assertFalse(m.audit(self.root)['reporting_complete'])
        with self.assertRaises(ValueError): m.install_catalog(self.root,dict(guideline='PRISMA-IPD',version='2015',official_url='https://www.prisma-statement.org/ipd',items=[]))
        c=dict(guideline='PRISMA-IPD',version='2015',official_url='https://www.prisma-statement.org/ipd',
            verified_by='Synthetic test only',verified_at='2026-10-31',items=[dict(id='synthetic',label='Synthetic only')])
        m.install_catalog(self.root,c); self.assertEqual(len(m.read(self.root/'checklist.json')),59)
    def test_export_and_refuse_complete(self):
        self.init(); out=Path(self.tmp.name)/'export'
        result=m.export(self.root,out); self.assertFalse(result['reporting_complete'])
        self.assertTrue((out/'PRISMA-S.csv').is_file())
        with self.assertRaisesRegex(ValueError,'reporting incomplete'): m.export(self.root,Path(self.tmp.name)/'strict',True)
        with self.assertRaisesRegex(ValueError,'new/empty'): m.export(self.root,out)
        self.assertEqual(m.safe('=1+1'),"'=1+1")
    def test_no_overwrite(self):
        self.init()
        with self.assertRaises(ValueError): self.init()
    def test_valid_statistics(self):
        self.init(); r=self.statistic(); result=m.audit_statistics([r],self.root)
        self.assertTrue(result['structural_pass']); self.assertFalse(result['pooling_approved'])
    def test_ratio_ci_denominators(self):
        self.init(); r=self.statistic(); r.update(estimate=-1,ci_lower=2,ci_upper=1,treatment_events=11,treatment_total=10)
        result=m.audit_statistics([r],self.root); self.assertGreaterEqual(len(result['errors']),3)
    def test_mixed_measures_flagged(self):
        self.init(); r=self.statistic(); other=copy.deepcopy(r); other.update(extraction_id='E2',effect_measure='RR',original_measure_label='risk ratio')
        result=m.audit_statistics([r,other],self.root)
        self.assertTrue(result['structural_pass']); self.assertTrue(any('mixed' in x for x in result['attention_flags']))
    def test_derivation_and_ambiguity(self):
        self.init(); r=self.statistic(); r.update(value_origin='calculated',effect_measure='unclear')
        self.assertFalse(m.audit_statistics([r],self.root)['structural_pass'])
    def test_nonfinite_rejected(self):
        self.init(); r=self.statistic(); r['estimate']=float('nan')
        self.assertFalse(m.audit_statistics([r],self.root)['structural_pass'])
    def test_original_label_conflict(self):
        self.init(); r=self.statistic(); r['original_measure_label']='relative risk'
        self.assertFalse(m.audit_statistics([r],self.root)['structural_pass'])
    def test_cli_and_advanced_handoff(self):
        script=Path(m.__file__)
        run=subprocess.run([sys.executable,str(script),'init',str(self.root),'--synthesis','network'],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr)
        run=subprocess.run([sys.executable,str(script),'plan',str(self.root),'--method','NMA'],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr)
        h=m.read(self.root/'ma-handoff.json'); self.assertEqual(h['status'],'external_method_handoff')
        self.assertEqual(h['verification_status'],'not_executed')
    def test_cli_strict_export_success(self):
        self.init(); self.confirm(); self.complete(); out=Path(self.tmp.name)/'final'
        run=subprocess.run([sys.executable,m.__file__,'export',str(self.root),str(out),'--require-complete'],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr)
        manifest=m.read(out/'export-manifest.json'); self.assertTrue(manifest['reporting_complete'])
        for name,expected in manifest['files'].items(): self.assertEqual(m.digest(out/name),expected)
    def test_scale_mismatch(self):
        self.init(); r=self.statistic(); r['scale']='original'
        self.assertFalse(m.audit_statistics([r],self.root)['structural_pass'])

if __name__=='__main__': unittest.main()
