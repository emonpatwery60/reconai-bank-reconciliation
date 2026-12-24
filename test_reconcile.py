import unittest
from io import BytesIO
from reconcile import *
from agent import tool_result

class Tests(unittest.TestCase):
    def test_sample(self):
        r=sample_result()
        self.assertEqual((r['matches'],r['exceptions']), (6,5))
        self.assertEqual(r['difference_cents'],107500)
        self.assertEqual({g['status'] for g in r['groups']}, set(ACTIONS))
        self.assertEqual(sum(g['difference_cents'] for g in r['groups']),r['difference_cents'])
    def test_no_false_match(self):
        l=read_csv('reference,date,description,amount\nX,2026-12-01,Test,10.00\n')
        b=read_csv('reference,date,description,amount\nY,2026-12-01,Test,10.00\n')
        r=reconcile(l,b)
        self.assertEqual((r['matches'],r['exceptions'],r['difference_cents']),(0,2,0))
    def test_duplicate(self):
        l=read_csv('reference,date,description,amount\nX,2026-12-01,Test,10.00\nX,2026-12-01,Test,10.00\n')
        r=reconcile(l,l[:1]); self.assertEqual(r['groups'][0]['status'],'Duplicate reference')
    def test_input_validation(self):
        for value in ('NaN','1.001','abc','Infinity'):
            with self.assertRaises(ValueError): cents(value)
        self.assertEqual(cents('-1.23'),-123)
    def test_report(self):
        from openpyxl import load_workbook
        w=load_workbook(BytesIO(export_report(sample_result())))
        self.assertEqual(w['Reconciliation'].max_row,12)
        self.assertEqual(w['Summary']['B4'].value,1075)
    def test_xlsx_import_and_text_safety(self):
        from openpyxl import Workbook,load_workbook
        w=Workbook(); s=w.active; s.append(COLUMNS); s.append(['X','2026-12-01','Demo',-10.20]); buf=BytesIO(); w.save(buf)
        self.assertEqual(read_file('example.xlsx',buf.getvalue())[0]['cents'],-1020)
        rows=read_csv('reference,date,description,amount\n=1+1,2026-12-01,=2+2,10\n')
        out=load_workbook(BytesIO(export_report(reconcile(rows,[]))))
        self.assertEqual(out['Ledger evidence']['C2'].data_type,'s')
    def test_readonly_tools(self):
        r=sample_result(); s=tool_result('get_exception_summary',{},r)
        self.assertEqual(len(s['exceptions_detail']),5)
        self.assertEqual(tool_result('get_transaction_evidence',{'reference':'R008'},r)['bank_count'],2)
        self.assertIn('error',tool_result('post_journal_entry',{},r))

if __name__=='__main__': unittest.main()
