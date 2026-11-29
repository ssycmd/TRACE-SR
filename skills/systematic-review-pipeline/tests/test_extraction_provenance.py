#!/usr/bin/env python3
import copy
import importlib.util
import tempfile
import unittest
from pathlib import Path
S=importlib.util.spec_from_file_location('provenance',Path(__file__).parents[1]/'scripts/audit_extraction_provenance.py')
m=importlib.util.module_from_spec(S); S.loader.exec_module(m)

class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.p=self.root/'paper.txt'; self.p.write_text('Methods: randomized overall 200, active 100, placebo 100.\nTable 1: overall 200, active 100, placebo 100.\nResults: analyzed overall 190.\nRegistry planned enrollment 250.\n')
    def tearDown(self): self.tmp.cleanup()
    def row(self,ident,value,role,coverage):
        base=dict(path='paper.txt',sha256=m.sha(self.p),source_role='publication_main',population='randomized',status='reported',value=value)
        text=dict(base,location='Methods',quote=f'active {value}' if role=='arm' and coverage==['active'] else f'placebo {value}' if role=='arm' else f'overall {value}')
        table=dict(base,location='Table 1',table_identity='Table 1',quote=text['quote'])
        return dict(extraction_id=ident,quantity='participants',selected_value=value,population='randomized',cohort_id='TRIAL1',time_window='baseline',unit='people',definition='actual randomized participants',
            source_role='publication_main',publication_available=True,text_check=text,table_check=table,
            set_role=role,coverage=coverage,composition='reported',analysis_ready=True,
            verification_status='human_verified',verified_by='Synthetic test reviewer',verified_at='2026-10-31')
    def test_reported_overall_includes_placebo(self):
        rows=[self.row('overall',200,'overall',['active','placebo']),self.row('placebo',100,'arm',['placebo'])]
        self.assertTrue(m.audit(rows,self.root)['analysis_ready_freeze_allowed'])
    def test_placebo_plus_overall_rejected(self):
        total=self.row('newtotal',200,'overall',['active','placebo']); total.update(composition='sum_disjoint_arms',component_ids=['overall','placebo'])
        rows=[self.row('overall',200,'overall',['active','placebo']),self.row('placebo',100,'arm',['placebo']),total]
        result=m.audit(rows,self.root); codes={e['code'] for e in result['errors']}
        self.assertIn('OVERALL_OR_SUBGROUP_USED_AS_ARM',codes); self.assertIn('OVERLAPPING_PARTICIPANT_SETS',codes)
    def test_disjoint_sum_valid(self):
        total=self.row('overall',200,'overall',['active','placebo']); total.update(composition='sum_disjoint_arms',component_ids=['active','placebo'])
        self.assertTrue(m.audit([self.row('active',100,'arm',['active']),self.row('placebo',100,'arm',['placebo']),total],self.root)['structural_pass'])
    def test_registry_override_rejected(self):
        row=self.row('overall',200,'overall',['active','placebo']); row.update(source_role='registry',selected_value=250)
        self.assertIn('REGISTRY_OVERRIDES_PUBLICATION',{e['code'] for e in m.audit([row],self.root)['errors']})
    def test_text_table_conflict_rejected(self):
        row=self.row('overall',200,'overall',['active','placebo']); row['text_check'].update(value=190,quote='overall 190')
        self.assertIn('TEXT_TABLE_CONFLICT_UNRESOLVED',{e['code'] for e in m.audit([row],self.root)['errors']})
    def test_table_absence_documented(self):
        row=self.row('overall',200,'overall',['active','placebo']); row['table_check'].update(status='not_reported',value=None,quote='',checked_scope='Table 1 all headers and rows checked')
        self.assertTrue(m.audit([row],self.root)['analysis_ready_freeze_allowed'])
    def test_missing_tablecheck(self):
        row=self.row('overall',200,'overall',['active','placebo']); row['table_check']={}
        self.assertFalse(m.audit([row],self.root)['structural_pass'])
    def test_population_mixing(self):
        total=self.row('overall',200,'overall',['active','placebo']); total.update(composition='sum_disjoint_arms',component_ids=['active','placebo'])
        other=self.row('placebo',100,'arm',['placebo']); other['population']='analyzed'
        self.assertFalse(m.audit([self.row('active',100,'arm',['active']),other,total],self.root)['structural_pass'])
    def test_sites_registry(self):
        row=self.row('sites',200,'overall',['active','placebo']); row.update(quantity='sites',unit='centers',source_role='registry',selected_value=250)
        self.assertFalse(m.audit([row],self.root)['analysis_ready_freeze_allowed'])
    def test_no_human_verification(self):
        row=self.row('overall',200,'overall',['active','placebo']); row['verification_status']='unverified'
        self.assertFalse(m.audit([row],self.root)['analysis_ready_freeze_allowed'])
    def test_ready_string_rejected(self):
        row=self.row('overall',200,'overall',['active','placebo']); row['analysis_ready']='false'
        self.assertFalse(m.audit([row],self.root)['analysis_ready_freeze_allowed'])
    def test_missing_derived_components(self):
        row=self.row('overall',200,'overall',['active','placebo']); row['composition']='sum_disjoint_arms'
        self.assertFalse(m.audit([row],self.root)['analysis_ready_freeze_allowed'])
    def test_registry_provisional_allowed_not_ready(self):
        row=self.row('overall',200,'overall',['active','placebo']); row.update(source_role='registry',selected_value=250,
            analysis_ready=False,value_use='supplemental_provisional',registry_status='planned',
            registry_check={'path':'paper.txt','sha256':m.sha(self.p),'location':'registry excerpt','status':'reported','value':250,'quote':'planned enrollment 250'})
        result=m.audit([row],self.root)
        self.assertTrue(result['structural_pass']); self.assertFalse(result['analysis_ready_freeze_allowed'])

if __name__=='__main__': unittest.main()
