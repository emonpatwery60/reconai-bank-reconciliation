import sys, unittest
from types import SimpleNamespace as NS
from unittest.mock import patch
from collections import Counter
from benchmark import fixture, score, run_suite, KINDS, SIZES
from assistant import answer, QUESTIONS, JobGate
from reconcile import read_csv, reconcile, sample_result
from agent import investigate
from workpaper import export_extended
from io import BytesIO
from openpyxl import load_workbook

class Version3Tests(unittest.TestCase):
    def test_fixture_reproducible(self):
        for n in SIZES:
            l,b,t=fixture(n);self.assertEqual((l,b,t),fixture(n));self.assertNotEqual((l,b,t),fixture(n,43))
            c=Counter(t.values());self.assertEqual(c['Exact match'],n-n//20)
            for k in KINDS:self.assertEqual(c[k],n//100)
            self.assertEqual(len(set(t)),n)
    def test_suite(self):
        for n,x in zip(SIZES,run_suite()):
            self.assertEqual((x['groups'],x['correct'],x['tp'],x['fp'],x['fn']), (n,n,n//20,0,0))
            self.assertEqual((x['accuracy'],x['precision'],x['recall']),(1,1,1));self.assertTrue(x['bridge_ok']);self.assertGreater(x['median_ms'],0)
    def test_scoring_not_hardcoded(self):
        r=sample_result(); truth={g['reference']:g['status'] for g in r['groups']}
        truth['R001']='Bank only';truth['R005']='Exact match'; truth['R006']='Amount mismatch'
        x=score(r,truth);self.assertEqual((x['fp'],x['fn'],x['correct']),(1,1,8));self.assertEqual(x['accuracy'],8/11)
    def test_public_assistant(self):
        r=sample_result(); self.assertIn('$1,075.00',answer(r,QUESTIONS[0])[0]); self.assertIn('R008',answer(r,QUESTIONS[1])[0]);self.assertEqual(answer(r,'Inspect a specific exception','R008')[1],['R008']);self.assertIn('$1,300.00',answer(r,'','R008')[0]);self.assertIn('No exception',answer(r,'','R001')[0]);self.assertIn('not',answer(r,QUESTIONS[4])[0])
    def test_rate_limit(self):
        t=[0]; gate=JobGate(limit=2,cooldown=10,clock=lambda:t[0]);self.assertTrue(gate.reserve()[0]);self.assertFalse(gate.reserve()[0]);t[0]=10;self.assertTrue(gate.reserve()[0]);t[0]=20;self.assertFalse(gate.reserve()[0])
    def test_large_export(self):
        l,b,t=fixture(1000);w=load_workbook(BytesIO(export_extended(reconcile(read_csv(l),read_csv(b)),{},[],False)));self.assertEqual(w['Reconciliation'].max_row,1001);self.assertEqual(w['Review tracking'].max_row,51);self.assertNotIn('Closing balance scenario',w.sheetnames)
    def test_live_mock(self):
        requests=[]
        calls=[NS(type='function_call',name='get_exception_summary',arguments='{}',call_id='a'),NS(type='function_call',name='get_transaction_evidence',arguments='{"reference":"R008"}',call_id='b')]
        replies=[NS(output=[c]) for c in calls]+[NS(output=[],output_text='Review the two bank records.',status='completed')]
        def create(**kwargs):requests.append(dict(kwargs));return replies.pop(0)
        fake=NS(OpenAI=lambda **kw:NS(responses=NS(create=create)))
        with patch.dict(sys.modules,{'openai':fake}):
            text,trace=investigate('fake-key','fake-model','Explain R008')
            with self.assertRaises(ValueError):investigate('fake','fake','x'*501)
        self.assertEqual(trace,['get_exception_summary','get_transaction_evidence: R008']);self.assertIn('Review',text);self.assertEqual(len(requests),3);self.assertTrue(all(x['store'] is False for x in requests));self.assertEqual(requests[0]['tool_choice']['name'],'get_exception_summary')
    def test_live_bounded_mock(self):
        calls=[]
        def create(**kwargs):
            calls.append(kwargs);return NS(output=[NS(type='function_call',name='get_exception_summary',arguments='{}',call_id=str(len(calls)))])
        fake=NS(OpenAI=lambda **kw:NS(responses=NS(create=create)))
        with patch.dict(sys.modules,{'openai':fake}):
            with self.assertRaises(RuntimeError):investigate('fake','fake','Explain R008')
        self.assertEqual(len(calls),4);self.assertEqual(calls[-1]['tool_choice'],'none')
if __name__=='__main__':unittest.main()
