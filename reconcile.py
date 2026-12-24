"""Deterministic transaction reconciliation. All arithmetic uses integer cents."""
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from datetime import date, datetime
import csv
from io import StringIO, BytesIO

COLUMNS = ('reference', 'date', 'description', 'amount')
MAX_ROWS = 2000

SAMPLE_LEDGER = '''reference,date,description,amount
R001,2026-12-01,Customer receipt,1200.00
R002,2026-12-01,Office supplies,-320.00
R003,2026-12-02,Internet bill,-85.00
R004,2026-12-03,Customer receipt,900.00
R005,2026-12-04,Vendor payment,-240.00
R006,2026-12-04,Card settlement,-160.00
R007,2026-12-05,Check payment,-450.00
R008,2026-12-06,Customer receipt,650.00
R009,2026-12-07,Rent,-300.00
R010,2026-12-08,Utilities,-75.00
'''
SAMPLE_BANK = '''reference,date,description,amount
R001,2026-12-01,Customer receipt,1200.00
R002,2026-12-01,Office supplies,-320.00
R003,2026-12-02,Internet bill,-85.00
R004,2026-12-03,Customer receipt,900.00
R005,2026-12-04,Vendor payment,-250.00
R006,2026-12-06,Card settlement,-160.00
R008,2026-12-06,Customer receipt,650.00
R008,2026-12-06,Customer receipt,650.00
R009,2026-12-07,Rent,-300.00
R010,2026-12-08,Utilities,-75.00
R011,2026-12-08,Bank service fee,-15.00
'''

def cents(value):
    try:
        d = Decimal(str(value).strip())
        if not d.is_finite() or abs(d) > Decimal('1000000000') or d != d.quantize(Decimal('0.01')):
            raise ValueError
        return int(d * 100)
    except (InvalidOperation, ValueError, TypeError, OverflowError):
        raise ValueError('Amount must be a finite signed number with at most two decimal places (no currency signs or commas).') from None

def parse_date(value):
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return date.fromisoformat(str(value).strip()).isoformat()

def parse_rows(rows):
    result = []
    for i, row in enumerate(rows, 2):
        if len(result) >= MAX_ROWS:
            raise ValueError(f'Maximum {MAX_ROWS} transactions per file.')
        try:
            ref = str(row['reference'] if row['reference'] is not None else '').strip().upper()
            desc = str(row['description'] if row['description'] is not None else '').strip()
            if not ref or len(ref) > 80 or len(desc) > 250:
                raise ValueError('Reference required (up to 80 characters); description up to 250 characters.')
            result.append({'reference':ref, 'date':parse_date(row['date']), 'description':desc, 'cents':cents(row['amount']), 'source_row':i})
        except (ValueError, KeyError, TypeError) as e:
            raise ValueError(f'Row {i}: {e}') from None
    return result

def read_csv(text):
    reader = csv.DictReader(StringIO(text))
    if tuple(reader.fieldnames or ()) != COLUMNS:
        raise ValueError('Required headers, in order: reference,date,description,amount')
    return parse_rows(reader)

def read_file(name, data):
    if len(data) > 2_000_000:
        raise ValueError('File exceeds the 2 MB limit.')
    if name.lower().endswith('.csv'):
        return read_csv(data.decode('utf-8-sig'))
    if name.lower().endswith('.xlsx'):
        from openpyxl import load_workbook
        from zipfile import ZipFile
        with ZipFile(BytesIO(data)) as z:
            if sum(x.file_size for x in z.infolist()) > 20_000_000:
                raise ValueError('Expanded workbook is too large.')
        wb = load_workbook(BytesIO(data), read_only=True, data_only=False, keep_links=False)
        try:
            ws = wb.worksheets[0]
            if ws.max_column and ws.max_column > 4:
                raise ValueError('Workbook must have exactly four columns.')
            iterator = ws.iter_rows(values_only=False, max_col=4)
            header = next(iterator, ())
            if tuple(c.value for c in header) != COLUMNS:
                raise ValueError('Required headers, in order: reference,date,description,amount')
            def rows():
                for i, cells in enumerate(iterator, 2):
                    if i > MAX_ROWS + 1:
                        raise ValueError(f'Maximum {MAX_ROWS} rows per file.')
                    if any(c.data_type == 'f' for c in cells):
                        raise ValueError('Formulas are not accepted; paste values into a new workbook.')
                    if any(c.value is not None for c in cells):
                        yield dict(zip(COLUMNS, (c.value for c in cells)))
            return parse_rows(rows())
        finally:
            wb.close()
    raise ValueError('Use CSV or XLSX files only.')

ACTIONS = {
    'Exact match':'No exception identified by the matching rule.',
    'Date difference':'Compare settlement dates and supporting documentation before clearing.',
    'Amount mismatch':'Compare invoice, remittance and bank detail; verify fees or entry errors.',
    'Duplicate reference':'Review all source rows and verify whether reference reuse or duplicate posting occurred.',
    'Ledger only':'Check outstanding items, cutoff and whether the transaction cleared later.',
    'Bank only':'Inspect bank detail and supporting records before proposing any ledger entry.',
}

def reconcile(ledger, bank):
    l, b = defaultdict(list), defaultdict(list)
    for row in ledger: l[row['reference']].append(row)
    for row in bank: b[row['reference']].append(row)
    groups = []
    for ref in sorted(set(l) | set(b)):
        lr, br = l[ref], b[ref]
        lc, bc = sum(x['cents'] for x in lr), sum(x['cents'] for x in br)
        if len(lr) > 1 or len(br) > 1: status = 'Duplicate reference'
        elif not lr: status = 'Bank only'
        elif not br: status = 'Ledger only'
        elif lc != bc: status = 'Amount mismatch'
        elif lr[0]['date'] != br[0]['date']: status = 'Date difference'
        else: status = 'Exact match'
        groups.append({'reference':ref, 'status':status, 'ledger_cents':lc, 'bank_cents':bc,
                       'difference_cents':bc-lc, 'ledger_count':len(lr), 'bank_count':len(br),
                       'ledger_rows':lr, 'bank_rows':br, 'review_action':ACTIONS[status]})
    lt, bt = sum(x['cents'] for x in ledger), sum(x['cents'] for x in bank)
    assert sum(x['difference_cents'] for x in groups) == bt-lt
    return {'ledger_total_cents':lt, 'bank_total_cents':bt, 'difference_cents':bt-lt,
            'ledger_count':len(ledger), 'bank_count':len(bank), 'groups':groups,
            'matches':sum(g['status']=='Exact match' for g in groups),
            'exceptions':sum(g['status']!='Exact match' for g in groups)}

def sample_result():
    return reconcile(read_csv(SAMPLE_LEDGER), read_csv(SAMPLE_BANK))

def money(n):
    return ('-' if n < 0 else '') + f'${abs(n)//100:,}.{abs(n)%100:02d}'

def table_rows(result):
    return [{'Reference':g['reference'], 'Status':g['status'], 'Ledger ($)':g['ledger_cents']/100,
             'Bank ($)':g['bank_cents']/100, 'Bank minus ledger ($)':g['difference_cents']/100,
             'Ledger rows':g['ledger_count'], 'Bank rows':g['bank_count'], 'Review action':g['review_action']} for g in result['groups']]

def export_report(result):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    wb = Workbook(); ws = wb.active; ws.title = 'Summary'
    ws.append(['Measure','Value'])
    for label, key in [('Ledger movement ($)','ledger_total_cents'),('Bank movement ($)','bank_total_cents'),('Bank minus ledger ($)','difference_cents')]:
        ws.append([label,result[key]/100]); ws.cell(ws.max_row,2).number_format = '#,##0.00;[Red](#,##0.00)'
    for label,key in [('Exact matches','matches'),('Exception groups','exceptions'),('Ledger transactions','ledger_count'),('Bank transactions','bank_count')]:
        ws.append([label,result[key]])
    ws.append(['Scope','Transaction movement only; not an ending-balance reconciliation.'])
    ws.append(['Control','Review required; no entries posted.'])
    detail = wb.create_sheet('Reconciliation')
    keys = ['Reference','Status','Ledger ($)','Bank ($)','Bank minus ledger ($)','Ledger rows','Bank rows','Review action']
    detail.append(keys)
    for r in table_rows(result):
        detail.append([r[k] for k in keys])
        for j in (3,4,5): detail.cell(detail.max_row,j).number_format = '#,##0.00;[Red](#,##0.00)'
    for side in ('ledger','bank'):
        sh=wb.create_sheet(side.title()+' evidence'); sh.append(['Reference','Date','Description','Amount ($)','Source row'])
        for g in result['groups']:
            for r in g[side+'_rows']:
                sh.append([r['reference'],r['date'],r['description'],r['cents']/100,r['source_row']]); sh.cell(sh.max_row,4).number_format='#,##0.00;[Red](#,##0.00)'
    for sh, widths in zip(wb.worksheets,([32,76],[20,24,17,17,24,15,15,80],[20,16,48,18,14],[20,16,48,18,14])):
        sh.freeze_panes='A2'; sh.auto_filter.ref=sh.dimensions
        for cell in sh[1]: cell.fill=PatternFill('solid',fgColor='14344B'); cell.font=Font(color='FFFFFF',bold=True)
        for i,w in enumerate(widths,1): sh.column_dimensions[get_column_letter(i)].width=w
        # Untrusted reference/description strings must stay text, never spreadsheet formulas.
        for row in sh.iter_rows(min_row=2):
            for cell in row:
                if isinstance(cell.value,str): cell.data_type='s'
    out=BytesIO(); wb.save(out); return out.getvalue()
