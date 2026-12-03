import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from pedagogy_tool.records import read, normalize, export, solution, validate, summarize
from pedagogy_tool.generate import generate_edu, generate_master, SmokeLLM
from pedagogy_tool.core.llm_client import Generation
ROOT=Path(__file__).resolve().parents[1]
class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.records=read(ROOT/'examples/curated.json')
    def test_evidence_is_consistent(self):
        subprocess.run([sys.executable,str(ROOT/'scripts/verify_evidence.py')],check=True,capture_output=True)
    def test_sft_roundtrip_preserves_target(self):
        for record in self.records:
            for fmt in ['alpaca','sharegpt']:
                restored=normalize(export(record,fmt))
                self.assertEqual(solution(restored),solution(record),(record['id'],fmt))
                self.assertEqual(restored['problem'],record['problem'])
    def test_teacher_ablation_does_not_insert_gold(self):
        r=copy.deepcopy(self.records[0]);r['reference']='UNIQUE_GOLD_SENTINEL'
        full=export(r,'alpaca')['output'];stripped=export(r,'alpaca',True)['output']
        self.assertIn('<reflection type="hint">',full);self.assertNotIn('<reflection',stripped)
        self.assertNotIn('UNIQUE_GOLD_SENTINEL',full);self.assertNotIn('UNIQUE_GOLD_SENTINEL',stripped)
    def test_tree_rejects_missing_parent_and_cycles(self):
        r=copy.deepcopy(self.records[0]);r['tree'][1]['parent_id']='missing'
        with self.assertRaises(ValueError):validate(r)
        r=copy.deepcopy(self.records[0]);r['tree'][1]['parent_id']=r['tree'][1]['node_id']
        with self.assertRaises(ValueError):validate(r)
    def test_summary_does_not_impute_master_verification(self):
        m=summarize(self.records)['methods'];self.assertEqual(m['master']['search_rollouts'],0)
        self.assertEqual(m['master']['terminal_verified_records'],0)
        self.assertEqual(m['edumcts']['terminal_verified_records'],5);self.assertEqual(m['edumcts']['tree_nodes'],97)
    def test_real_search_engine_offline(self):
        r=generate_edu({'problem':'Solve x+2=5.','reference':'3'},SmokeLLM(),rollouts=8,depth=4)
        validate(r);self.assertEqual(len([e for e in r['events'] if e['kind']=='backup']),8)
        self.assertEqual(r['search']['correct_rate'],1);self.assertGreater(len(r['tree']),4)
        self.assertTrue(r['provenance']['retained'])
    def test_master_scenarios_and_reference_visibility(self):
        class Client:
            cfg=SmokeLLM.cfg
            def _chat(self,system,user,**kwargs):
                self.requests.append((system,user));return Generation('A complete mock response.','stop')
            def __init__(self):self.requests=[]
        sample={'problem':'Q','reference':'GOLD_SENTINEL'}
        for scene,expected in [('error_correction',3),('debate',3),('analogical',4)]:
            c=Client();r=generate_master(sample,c,scene,{'problem':'Distinct analogy','reference':'3'})
            validate(r);self.assertEqual(len(r['turns']),expected)
            self.assertTrue(r['provenance']['reference_visible_to_final_student'])
            self.assertTrue(any('GOLD_SENTINEL' in u for _,u in c.requests))
        with self.assertRaises(ValueError):generate_master(sample,Client(),'analogical',sample)
    def test_cli_offline_pipeline_and_api_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);base=[sys.executable,'-m','pedagogy_tool']
            def cli(*args,ok=True):
                r=subprocess.run(base+list(args),cwd=ROOT,capture_output=True,text=True)
                self.assertEqual(r.returncode==0,ok,r.stderr);return r
            cli('replay','--output',str(tmp/'r.jsonl'))
            cli('convert','--input',str(tmp/'r.jsonl'),'--format','sharegpt','--output',str(tmp/'s.json'))
            cli('validate','--input',str(tmp/'r.jsonl'));cli('summarize','--input',str(tmp/'r.jsonl'),'--output',str(tmp/'summary.json'))
            self.assertEqual(len(json.loads((tmp/'s.json').read_text())),8)
            cli('generate','--method','edumcts','--input','examples/seeds.json','--output',str(tmp/'bad.json'),ok=False)
            self.assertFalse((tmp/'bad.json').exists())
if __name__=='__main__':unittest.main()
