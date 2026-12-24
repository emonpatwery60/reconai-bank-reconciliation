"""Illustrative closing balance case; assumed confirmations are not inferred from transactions."""
from io import BytesIO
from datetime import datetime, timezone
from reconcile import export_report, sample_result

# Separate training assumptions: same opening cash balance; all five items reviewed.
CASE = [
 ('R007','Bank','Outstanding check',-45000,'Assume check was issued before cutoff and not yet cleared.'),
 ('R008','Bank','Bank duplicate receipt correction',-65000,'Assume bank confirmed its duplicate posting and correction is pending.'),
 ('R005','Book','Vendor payment underrecorded',-1000,'Assume invoice confirms $250 payment and $10 additional expense was omitted.'),
 ('R011','Book','Unrecorded bank service fee',-1500,'Assume bank advice confirms a valid $15 fee.'),
 ('R006','None','Settlement timing',0,'Assume both dates fall in the period and settlement was verified.'),
]
JOURNAL = [('R005','Vendor expense',1000,0),('R005','Cash',0,1000),('R011','Bank fees expense',1500,0),('R011','Cash',0,1500)]

def closing_case():
    r=sample_result(); opening=5000000
    bank=opening+r['bank_total_cents']; book=opening+r['ledger_total_cents']
    ba=sum(x[3] for x in CASE if x[1]=='Bank'); la=sum(x[3] for x in CASE if x[1]=='Book')
    return {'opening':opening,'bank':bank,'book':book,'bank_adj':ba,'book_adj':la,'adjusted_bank':bank+ba,'adjusted_book':book+la,'residual':bank+ba-book-la}

def review_event(ref, status, previous):
    return {'Time (UTC)':datetime.now(timezone.utc).isoformat(timespec='seconds'),'Reference':ref,'Previous status':previous,'New status':status}

def export_extended(result, reviews, events, include_case):
    from openpyxl import load_workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb=load_workbook(BytesIO(export_report(result)))
    s=wb.create_sheet('Review tracking'); s.append(['Reference','Review status','Reviewer note'])
    for g in result['groups']:
        if g['status']!='Exact match':
            v=reviews.get(g['reference'],{}); s.append([g['reference'],v.get('status','Pending'),v.get('note','')])
    s=wb.create_sheet('Session activity'); s.append(['Time (UTC)','Reference','Previous status','New status'])
    for e in events:s.append([e[k] for k in ['Time (UTC)','Reference','Previous status','New status']])
    if include_case:
        d=closing_case(); s=wb.create_sheet('Closing balance scenario'); s.append(['Training scenario — assumed confirmations only','USD'])
        for k,v in d.items():s.append([k.replace('_',' ').title(),v/100]);s.cell(s.max_row,2).number_format='#,##0.00;[Red](#,##0.00)'
        s.append(['Reference','Side','Adjustment','USD','Assumed support'])
        for ref,side,desc,amount,support in CASE:s.append([ref,side,desc,amount/100,support]);s.cell(s.max_row,4).number_format='#,##0.00;[Red](#,##0.00)'
        s=wb.create_sheet('Proposed journal entries');s.append(['Reference','Account','Debit ($)','Credit ($)','Status'])
        for ref,account,dr,cr in JOURNAL:s.append([ref,account,dr/100,cr/100,'Illustrative only; not posted'])
        for row in s.iter_rows(min_row=2):
            for c in row[2:4]:c.number_format='#,##0.00'
    for s in wb.worksheets[4:]:
        s.freeze_panes='A2'
        for c in s[1]:c.fill=PatternFill('solid',fgColor='14344B');c.font=Font(color='FFFFFF',bold=True)
        for row in s.iter_rows():
            for c in row:
                if isinstance(c.value,str):c.data_type='s'
        for col in s.columns:
            s.column_dimensions[get_column_letter(col[0].column)].width=min(95,max(16,max(len(str(c.value or '')) for c in col)+2))
    out=BytesIO();wb.save(out);return out.getvalue()
