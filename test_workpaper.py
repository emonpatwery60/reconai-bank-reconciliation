import unittest
from io import BytesIO
from openpyxl import load_workbook
from workpaper import *
class WorkpaperTests(unittest.TestCase):
    def test_balances(self):
        d=closing_case();self.assertEqual((d['bank'],d['book'],d['adjusted_bank'],d['adjusted_book'],d['residual']),(5219500,5112000,5109500,5109500,0))
    def test_journal(self):
        for ref in {x[0] for x in JOURNAL}:
            self.assertEqual(sum(x[2] for x in JOURNAL if x[0]==ref),sum(x[3] for x in JOURNAL if x[0]==ref))
        self.assertEqual(sum(x[3]-x[2] for x in JOURNAL if x[1]=='Cash'),2500)
    def test_export(self):
        w=load_workbook(BytesIO(export_extended(sample_result(),{'R005':{'status':'Reviewed','note':'=1+1'}},[review_event('R005','Reviewed','Pending')],True)))
        self.assertEqual(len(w.worksheets),8);self.assertEqual(w['Review tracking']['C2'].data_type,'s');self.assertEqual(w['Review tracking']['B2'].value,'Reviewed');self.assertEqual(w['Closing balance scenario']['B9'].value,0)
    def test_upload_scope(self):
        w=load_workbook(BytesIO(export_extended(sample_result(),{},[],False)));self.assertNotIn('Closing balance scenario',w.sheetnames)
if __name__=='__main__':unittest.main()
