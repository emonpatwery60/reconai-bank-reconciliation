"""Formula-driven Excel export for a fixed reconciliation snapshot.
Uses XlsxWriter cached values for immediate viewing; Excel recalculates on open.
No user-provided text is interpreted as a formula or hyperlink.
"""
from io import BytesIO
from datetime import datetime
from workpaper import CASE, JOURNAL, closing_case


def export_workbook(result, reviews, events, include_case=False):
    import xlsxwriter
    if include_case:
        from reconcile import sample_result
        if result != sample_result():
            raise ValueError('Closing balance scenario is restricted to the built-in sample.')
    buf = BytesIO()
    wb = xlsxwriter.Workbook(buf, {'in_memory': True, 'strings_to_formulas': False,
                                  'strings_to_urls': False, 'strings_to_numbers': False})
    wb.set_calc_mode('auto')
    header = wb.add_format({'bold': True,'font_color':'#FFFFFF','bg_color':'#163349','text_wrap':True,'valign':'vcenter'})
    cash = wb.add_format({'num_format':'$#,##0.00;[Red]($#,##0.00);$0.00','font_color':'#163349'})
    computed = wb.add_format({'num_format':'$#,##0.00;[Red]($#,##0.00);$0.00','font_color':'#126A70','bg_color':'#EDF7F7'})
    calc_num = wb.add_format({'num_format':'0','font_color':'#126A70','bg_color':'#EDF7F7'})
    calc_text = wb.add_format({'font_color':'#126A70','bg_color':'#EDF7F7'})
    date_fmt = wb.add_format({'num_format':'yyyy-mm-dd'})
    wrap = wb.add_format({'text_wrap':True,'valign':'top'})
    bad = wb.add_format({'bg_color':'#FCE9E7','font_color':'#9C302A'})
    def sheet(name, labels, widths):
        s=wb.add_worksheet(name);s.freeze_panes(1,0);s.set_row(0,30)
        for i,w in enumerate(widths):s.set_column(i,i,w)
        s.write_row(0,0,labels,header);return s
    def string(s,row,col,value,fmt=None):s.write_string(row,col,str(value),fmt)
    def formula(s,row,col,f,value,fmt=computed):s.write_formula(row,col,f,fmt,value)
    def filtered(s,n,m):
        if n:s.autofilter(0,0,n,m-1)
    groups=result['groups']; n=len(groups); end=max(2,n+1)
    summary=sheet('Summary',['Measure','Value','Explanation'],[34,24,88])
    detail=sheet('Reconciliation',['Reference','Status (formula)','Ledger ($)','Bank ($)','Bank less ledger ($)','Ledger rows','Bank rows','Review guidance (snapshot)'],[23,24,18,18,22,15,15,70])
    sources={}; counts={}
    for side in ('ledger','bank'):
        s=sheet(side.title()+' evidence',['Reference','Date','Description','Amount ($)','Original source row'],[25,16,44,20,22]); sources[side]=s
        rows=[r for g in groups for r in g[side+'_rows']]
        for i,r in enumerate(rows,1):
            string(s,i,0,r['reference']);s.write_datetime(i,1,datetime.fromisoformat(r['date']),date_fmt);string(s,i,2,r['description']);s.write_number(i,3,r['cents']/100,cash);s.write_number(i,4,r['source_row'])
        counts[side]=len(rows); filtered(s,len(rows),5)
    def rng(side,col):return f"'{side.title()} evidence'!${col}$2:${col}${max(2,counts[side]+1)}"
    for i,g in enumerate(groups,1):
        row=i+1; string(detail,i,0,g['reference']); string(detail,i,7,g['review_action'],wrap)
        # EXACT inside SUMPRODUCT preserves literal text, including leading zeros,
        # wildcard characters and strings that Excel criteria may coerce to numbers.
        def matches(side):return f'--EXACT(A{row},{rng(side,"A")})'
        for side,col,count_col in [('ledger',2,5),('bank',3,6)]:
            formula(detail,i,col,f'=ROUND(SUMPRODUCT({matches(side)},{rng(side,"D")}),2)',g[side+'_cents']/100)
            formula(detail,i,count_col,f'=SUMPRODUCT({matches(side)})',g[side+'_count'],calc_num)
        formula(detail,i,4,f'=ROUND(D{row}-C{row},2)',g['difference_cents']/100)
        ld=f'SUMPRODUCT({matches("ledger")},{rng("ledger","B")})'; bd=f'SUMPRODUCT({matches("bank")},{rng("bank","B")})'
        status=f'=IF(OR(F{row}>1,G{row}>1),"Duplicate reference",IF(F{row}+G{row}=0,"No source rows",IF(F{row}=0,"Bank only",IF(G{row}=0,"Ledger only",IF(C{row}<>D{row},"Amount mismatch",IF({ld}<>{bd},"Date difference","Exact match"))))))'
        formula(detail,i,1,status,g['status'],calc_text)
    filtered(detail,n,8);detail.conditional_format(f'B2:B{end}',{'type':'text','criteria':'not containing','value':'Exact match','format':bad})
    lt=result['ledger_total_cents']/100; bt=result['bank_total_cents']/100; diff=result['difference_cents']/100
    summary_rows=[('Ledger movement',f'=ROUND(SUM({rng("ledger","D")}),2)',lt,computed,'Sum of exported ledger evidence.'),('Bank movement',f'=ROUND(SUM({rng("bank","D")}),2)',bt,computed,'Sum of exported bank evidence.'),('Bank less ledger','=ROUND(B3-B2,2)',diff,computed,'Positive means bank movement exceeds book movement.'),('Exact matches',f'=COUNTIF(Reconciliation!B2:B{end},"Exact match")',result['matches'],calc_num,'Unique reference, signed amount and date.'),('Exception groups',f'=COUNTA(Reconciliation!A2:A{end})-B5',result['exceptions'],calc_num,'All groups not classified as exact matches.'),('Ledger source rows',f'=COUNTA({rng("ledger","A")})',counts['ledger'],calc_num,'Count of nonempty source references.'),('Bank source rows',f'=COUNTA({rng("bank","A")})',counts['bank'],calc_num,'Count of nonempty source references.'),('Group movement bridge',f'=ROUND(SUM(Reconciliation!E2:E{end}),2)',diff,computed,'Sum of signed group differences.'),('Unexplained bridge difference','=ROUND(B4-B9,2)',0,computed,'Must equal zero; does not establish resolution.'),('Ledger row coverage',f'=B7-SUM(Reconciliation!F2:F{end})',0,calc_num,'Must equal zero; checks source row coverage.'),('Bank row coverage',f'=B8-SUM(Reconciliation!G2:G{end})',0,calc_num,'Must equal zero; checks source row coverage.')]
    for i,(label,f,val,fmt,note) in enumerate(summary_rows,1):
        string(summary,i,0,label);formula(summary,i,1,f,val,fmt);string(summary,i,2,note,wrap)
    for i,(label,note) in enumerate([('Scope','Transaction movement; closing balance case is a separate training scenario.'),('Workbook use','Formulas recalculate existing references, amounts and dates. Re-export after adding/removing rows or references; review guidance and notes are snapshots.'),('Control','Never post adjustments from this workbook alone. Fictional records only.'),('Legend','Teal cells contain formulas. Source evidence and assumed adjustments are inputs.')],len(summary_rows)+2):
        string(summary,i,0,label);string(summary,i,2,note,wrap);summary.set_row(i,32)
    summary.conditional_format('B10:B12',{'type':'cell','criteria':'!=','value':0,'format':bad})
    s=sheet('Review tracking',['Reference','Review status','Reviewer note'],[24,23,84]);i=0
    for g in groups:
        if g['status']=='Exact match':continue
        i+=1; v=reviews.get(g['reference'],{});string(s,i,0,g['reference']);string(s,i,1,v.get('status','Pending'));string(s,i,2,v.get('note',''),wrap)
    filtered(s,i,3)
    s=sheet('Session activity',['Time (UTC)','Reference','Previous status','New status'],[29,25,24,24])
    for i,e in enumerate(events,1):
        for j,k in enumerate(['Time (UTC)','Reference','Previous status','New status']):string(s,i,j,e[k])
    filtered(s,len(events),4)
    if include_case:
        d=closing_case();s=sheet('Closing balance scenario',['Training scenario (assumed evidence)','USD','Notes','Signed adjustment ($)','Assumed support'],[41,23,42,23,83])
        string(s,1,0,'Opening balance');s.write_number(1,1,d['opening']/100,cash);string(s,1,2,'Fictional common opening balance')
        for row,label,f,key in [(2,'Unadjusted bank','=ROUND(B2+Summary!B3,2)','bank'),(3,'Unadjusted book','=ROUND(B2+Summary!B2,2)','book'),(4,'Bank adjustments','=ROUND(SUMIF(B12:B16,"Bank",D12:D16),2)','bank_adj'),(5,'Book adjustments','=ROUND(SUMIF(B12:B16,"Book",D12:D16),2)','book_adj'),(6,'Adjusted bank','=ROUND(B3+B5,2)','adjusted_bank'),(7,'Adjusted book','=ROUND(B4+B6,2)','adjusted_book'),(8,'Remaining difference','=ROUND(B7-B8,2)','residual')]:
            string(s,row,0,label);formula(s,row,1,f,d[key]/100)
        string(s,9,0,'Separate training assumptions; not inferred from uploaded files.');s.write_row(10,0,['Reference','Side','Adjustment','Signed USD','Assumed support'],header)
        for i,(ref,side,desc,amount,support) in enumerate(CASE,11):
            string(s,i,0,ref);string(s,i,1,side);string(s,i,2,desc,wrap);s.write_number(i,3,amount/100,cash);string(s,i,4,support,wrap);s.set_row(i,32)
        s.conditional_format('B9',{'type':'cell','criteria':'!=','value':0,'format':bad})
        s=sheet('Proposed journal entries',['Reference','Account','Debit ($)','Credit ($)','Status'],[22,30,20,20,42])
        # Link each illustrative entry to its corresponding signed assumption.
        case_row={ref:i+12 for i,(ref,*_) in enumerate(CASE)}
        for i,(ref,account,dr,cr) in enumerate(JOURNAL,1):
            string(s,i,0,ref);string(s,i,1,account);string(s,i,4,'Illustrative only; not posted')
            f=f"=-'Closing balance scenario'!D{case_row[ref]}"
            if dr:formula(s,i,2,f,dr/100);s.write_number(i,3,0,cash)
            else:s.write_number(i,2,0,cash);formula(s,i,3,f,cr/100)
        endj=len(JOURNAL)+1;row=len(JOURNAL)+1;string(s,row,1,'Total');formula(s,row,2,f'=ROUND(SUM(C2:C{endj}),2)',sum(x[2] for x in JOURNAL)/100);formula(s,row,3,f'=ROUND(SUM(D2:D{endj}),2)',sum(x[3] for x in JOURNAL)/100)
        string(s,row+1,1,'Debit less credit');formula(s,row+1,2,f'=ROUND(C{row+1}-D{row+1},2)',0)
        string(s,row+2,1,'Cash change less book adjustments');formula(s,row+2,2,f'=ROUND(SUMIF(B2:B{endj},"Cash",C2:C{endj})-SUMIF(B2:B{endj},"Cash",D2:D{endj})-\'Closing balance scenario\'!B6,2)',0)
    wb.close();return buf.getvalue()
