#!/usr/bin/env python3
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
AUDIT=Path(__file__).parents[1]/'scripts/audit_extraction.py'

class FreezeTests(unittest.TestCase):
    def run_case(self,rows,strict=False):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); inp=root/'input.jsonl'; inp.write_text(''.join(json.dumps(r)+'\n' for r in rows))
            cmd=[sys.executable,str(AUDIT),'--extraction',str(inp),'--out-dir',str(root/'out')]
            if strict: cmd.append('--require-freeze')
            proc=subprocess.run(cmd,capture_output=True,text=True)
            self.assertIn(proc.returncode,[0,2],proc.stderr)
            return proc.returncode,json.loads((root/'out/extraction_audit_summary.json').read_text())
    def cell(self,ready=False):
        return dict(extraction_id='X',analysis_ready=ready,verification_status='human_verified' if ready else 'unverified',
            study_id='S',report_id='R',outcome_id='O',outcome_definition='Outcome',time_origin='randomization',time_window='90 days',estimand='risk ratio',data_type='binary',analysis_population='ITT',
            treatment_events=1,treatment_total=10,control_events=2,control_total=10,
            source_document_sha256='a'*64,source_anchor={'location_label':'Table 1','excerpt':'value','quote_verification':'human_verified' if ready else 'unverified'})
    def test_empty(self):
        code,r=self.run_case([]); self.assertFalse(r['analysis_ready_freeze_allowed']); self.assertEqual(code,0)
    def test_zero_ready_draft(self):
        code,r=self.run_case([self.cell()]); self.assertTrue(r['data_integrity_pass']); self.assertFalse(r['analysis_ready_freeze_allowed'])
    def test_zero_ready_strict(self): self.assertEqual(self.run_case([self.cell()],True)[0],2)
    def test_ready_verified(self): self.assertTrue(self.run_case([self.cell(True)],True)[1]['analysis_ready_freeze_allowed'])
    def test_mixed_subset(self):
        other=self.cell(); other['extraction_id']='Y'
        self.assertFalse(self.run_case([self.cell(True),other],True)[1]['analysis_ready_freeze_allowed'])
    def test_fake_ready(self):
        c=self.cell(); c['analysis_ready']=True
        self.assertFalse(self.run_case([c],True)[1]['analysis_ready_freeze_allowed'])
    def test_string_ready(self):
        c=self.cell(True); c['analysis_ready']='false'
        self.assertFalse(self.run_case([c],True)[1]['analysis_ready_freeze_allowed'])
    def test_bad_binary(self):
        c=self.cell(True); c.update(data_type='binary',treatment_events=-1,treatment_total=10,control_events=2,control_total=10)
        self.assertFalse(self.run_case([c],True)[1]['analysis_ready_freeze_allowed'])

if __name__=='__main__': unittest.main()
