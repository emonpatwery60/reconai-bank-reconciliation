import unittest
from io import BytesIO
from openpyxl import load_workbook
from reconcile import sample_result, read_csv, reconcile
from report_v4 import export_workbook
from challenge import run_challenges, challenge_cases, csv_text
from benchmark import fixture
from workpaper import review_event

class Version4Tests(unittest.TestCase):
    def test_edge_cases(self):
        tests=run_challenges()
        self.assertEqual(len(tests),5)
        self.assertEqual(sum(x['groups'] for x in tests),21)
        self.assertEqual(sum(x['tp'] for x in tests),12)
        self.assertTrue(all(x['accuracy']==1 and x['bridge_ok'] and x['fp']==0 and x['fn']==0 for x in tests))
        self.assertEqual(tests[2]['net_difference'],0)
        self.assertEqual(tests[2]['flagged'],3)
    def test_formulas_and_cached_values(self):
        data=export_workbook(sample_result(),{},[],True)
        w=load_workbook(BytesIO(data));c=load_workbook(BytesIO(data),data_only=True)
        for addr in ['B2','B3','B4','B5','B6','B7','B8','B9','B10','B11','B12']:
            self.assertEqual(w['Summary'][addr].data_type,'f')
        self.assertEqual([c['Summary'].cell(i,2).value for i in range(2,13)],[1120,2195,1075,6,5,10,11,1075,0,0,0])
        for col in 'BCDEFG':self.assertEqual(w['Reconciliation'][col+'2'].data_type,'f')
        self.assertIn('EXACT',w['Reconciliation']['C2'].value)
        for r,g in enumerate(sample_result()['groups'],2):
            self.assertEqual([c['Reconciliation'].cell(r,i).value for i in range(1,8)],[g['reference'],g['status'],g['ledger_cents']/100,g['bank_cents']/100,g['difference_cents']/100,g['ledger_count'],g['bank_count']])
        self.assertTrue(w.calculation.fullCalcOnLoad)
    def test_closing_and_journal_formulas(self):
        d=export_workbook(sample_result(),{},[],True);w=load_workbook(BytesIO(d));c=load_workbook(BytesIO(d),data_only=True)
        s=w['Closing balance scenario'];v=c[s.title]
        self.assertEqual([v.cell(i,2).value for i in range(2,10)],[50000,52195,51120,-1100,-25,51095,51095,0])
        for r in range(3,10):self.assertEqual(s.cell(r,2).data_type,'f')
        j=w['Proposed journal entries'];v=c[j.title]
        self.assertEqual(j['C2'].data_type,'f');self.assertEqual(j['D3'].data_type,'f')
        self.assertEqual([v['C6'].value,v['D6'].value,v['C7'].value,v['C8'].value],[25,25,0,0])
    def test_literal_references_and_text_safety(self):
        rows=read_csv('reference,date,description,amount\n001,2026-12-01,=2+2,10\n1,2026-12-01,https://example.com,20\n=1+1,2026-12-01,Test,2\nA*,2026-12-01,Test,5\n')
        r=reconcile(rows,rows);b=export_workbook(r,{},[],False);w=load_workbook(BytesIO(b));c=load_workbook(BytesIO(b),data_only=True)
        source=w['Ledger evidence'];self.assertEqual(source['A2'].value,'001');self.assertEqual(source['C2'].data_type,'s');self.assertIsNone(source['C3'].hyperlink)
        self.assertEqual(source['A4'].data_type,'s');self.assertEqual(c['Reconciliation']['C2'].value,10);self.assertEqual(c['Reconciliation']['C3'].value,20)
    def test_review_note_safety(self):
        d=export_workbook(sample_result(),{'R005':{'status':'Reviewed','note':'=1+1'}},[review_event('R005','Reviewed','Pending')],True)
        w=load_workbook(BytesIO(d));self.assertEqual(w['Review tracking']['C2'].data_type,'s');self.assertEqual(w['Review tracking']['B2'].value,'Reviewed');self.assertEqual(w['Session activity']['D2'].value,'Reviewed')
    def test_large_export(self):
        l,b,t=fixture(1000);r=reconcile(read_csv(l),read_csv(b));d=export_workbook(r,{},[],False)
        w=load_workbook(BytesIO(d),data_only=True);self.assertEqual(w['Reconciliation'].max_row,1001);self.assertEqual(w['Summary']['B5'].value,950);self.assertEqual(w['Summary']['B6'].value,50);self.assertEqual(w['Summary']['B10'].value,0);self.assertNotIn('Closing balance scenario',w.sheetnames)
    def test_empty_and_scope(self):
        d=export_workbook(reconcile([],[]),{},[],False);w=load_workbook(BytesIO(d),data_only=True)
        self.assertEqual(w['Summary']['B4'].value,0);self.assertEqual(w['Summary']['B6'].value,0)
        with self.assertRaises(ValueError):export_workbook(reconcile([],[]),{},[],True)

if __name__=='__main__':unittest.main()
