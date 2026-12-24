import os, hashlib, hmac
import pandas as pd
import streamlit as st
from reconcile import SAMPLE_BANK,SAMPLE_LEDGER,read_csv,read_file,reconcile,money,table_rows
from agent import investigate
from benchmark import SIZES, fixture, run_suite
from assistant import QUESTIONS, answer, JobGate
from workpaper import closing_case,CASE,JOURNAL,review_event,export_extended

st.set_page_config(page_title='ReconAI | Financial Reconciliation',page_icon='📊',layout='wide',initial_sidebar_state='expanded')
st.markdown('''<style>
.block-container {max-width:1320px;padding-top:2rem;padding-bottom:2rem;}
[data-testid="stMetric"] {border:1px solid rgba(120,140,155,.30);border-radius:12px;padding:18px;background:rgba(120,150,170,.045);}
[data-testid="stMetricValue"] {font-size:1.7rem;}
[data-testid="stSidebar"] {border-right:1px solid rgba(120,140,155,.25);}
.recon-hero {background:linear-gradient(112deg,#102C43,#185A69);padding:30px 32px;border-radius:15px;margin-bottom:1.1rem;color:#fff;}
.recon-hero h1 {color:#fff!important;font-size:2.25rem;margin:0;padding:8px 0;letter-spacing:-.035em;}
.recon-hero p {color:#D8E8ED;margin:6px 0;}
.recon-kicker {font-size:.74rem;font-weight:700;letter-spacing:.16em;color:#A8DEDA;}
.recon-pill {display:inline-block;border:1px solid #6D9DA5;border-radius:30px;padding:4px 10px;font-size:.75rem;color:#E2F0F0;margin-top:9px;}
[data-testid="stRadio"] div[role="radiogroup"] {gap:.75rem;flex-wrap:wrap;}
[data-testid="stRadio"] div[role="radiogroup"] label {padding:4px 7px;}

</style>''',unsafe_allow_html=True)

def setting(name,default=''):
    try:return st.secrets.get(name,os.environ.get(name,default))
    except Exception:return os.environ.get(name,default)

@st.cache_resource(show_spinner=False)
def live_gate():return JobGate()

@st.cache_data(show_spinner=False,max_entries=1)
def demo_ai(model,fingerprint,_key):return investigate(_key,model)


def source(rows):
    return pd.DataFrame([{'Reference':x['reference'],'Date':x['date'],'Description':x['description'],'Amount ($)':x['cents']/100,'Source row':x['source_row']} for x in rows],columns=['Reference','Date','Description','Amount ($)','Source row'])

def show_table(rows):st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)

st.markdown('<div class="recon-hero"><div class="recon-kicker">RECONAI &nbsp; / &nbsp; PORTFOLIO EDITION 3.0</div><h1>Financial reconciliation workspace</h1><p>Match transactions. Investigate exceptions. Prepare review-ready workpapers.</p><span class="recon-pill">READ-ONLY &nbsp; • &nbsp; FICTIONAL DATA &nbsp; • &nbsp; HUMAN REVIEW</span></div>',unsafe_allow_html=True)
with st.expander('New here? Explore the recruiter demo',expanded=False):
    st.write('1. Choose the built-in case or a larger benchmark in the sidebar. 2. Run reconciliation. 3. Inspect an exception and save a review note. 4. Explore closing balances, ask a guided question and download an Excel report. 5. Visit Benchmark to see measured accuracy.')
    st.caption('Python calculates the amounts. The live owner-only AI retrieves evidence and explains exceptions. The public assistant uses deterministic answers and a recorded AI example; it does not make paid requests.')
with st.sidebar:
    st.header('ReconAI')
    mode=st.radio('Data source',['Built-in fictional demo','Synthetic benchmark','Upload fictional files'])
    size=st.selectbox('Reference groups',SIZES,format_func=lambda n:f'{n:,} groups') if mode=='Synthetic benchmark' else None
    seed=42
    if size:st.caption('Fixed seed 42 · 5% injected exception groups')
    st.divider()
    st.caption('Matching policy: unique shared reference, identical signed amount and identical date. Other groups require review.')
    st.caption('USD • Receipts positive • Payments negative')
    if size:
        lcsv,bcsv,truth=fixture(size,seed)
    else:
        lcsv,bcsv,truth=SAMPLE_LEDGER,SAMPLE_BANK,None
    st.download_button('Download ledger CSV',lcsv,'ledger.csv','text/csv',use_container_width=True)
    st.download_button('Download bank CSV',bcsv,'bank.csv','text/csv',use_container_width=True)
    st.caption('Review tracking lasts for the current browser session only.')

sample=mode=='Built-in fictional demo'
if sample:
    ledger,bank=read_csv(SAMPLE_LEDGER),read_csv(SAMPLE_BANK); sig='sample-v3'
elif size:
    ledger,bank=read_csv(lcsv),read_csv(bcsv); sig=f'benchmark-{size}-{seed}'
else:
    st.info('Upload fictional practice files only. First worksheet, up to 2 MB and 2,000 rows per file. Uploaded content is processed by the host but is never sent to the AI.')
    a,b=st.columns(2);lf=a.file_uploader('General ledger',type=['csv','xlsx']);bf=b.file_uploader('Bank transactions',type=['csv','xlsx'])
    if not lf or not bf:st.stop()
    try:
        ledger,bank=read_file(lf.name,lf.getvalue()),read_file(bf.name,bf.getvalue());sig=hashlib.sha256(lf.getvalue()).hexdigest()+hashlib.sha256(bf.getvalue()).hexdigest()
    except Exception as e:st.error(f'Import failed: {e}');st.stop()
if st.session_state.get('signature')!=sig:
    st.session_state.update(signature=sig,result=None,reviews={},events=[])
    st.session_state.pop('ai_result',None)
    st.session_state.pop('chat_result',None)
    if sample:st.session_state['result']=reconcile(ledger,bank)
if st.button('Run reconciliation',type='primary',use_container_width=True):
    st.session_state['result']=reconcile(ledger,bank)
    # Re-running identical records keeps review notes; changing records resets them.
if st.session_state['result'] is None:
    with st.expander('Preview source files',expanded=True):
        a,b=st.columns(2);a.dataframe(source(ledger),hide_index=True);b.dataframe(source(bank),hide_index=True)
    st.info('Select Run reconciliation to open the workspace.');st.stop()
r=st.session_state['result']; groups=r['groups']; exceptions=[g for g in groups if g['status']!='Exact match']; reviews=st.session_state['reviews'];events=st.session_state['events']
cols=st.columns(4)
for c,(label,val) in zip(cols,[('Ledger movement',money(r['ledger_total_cents'])),('Bank movement',money(r['bank_total_cents'])),('Bank less ledger',money(r['difference_cents'])),('Exceptions',r['exceptions'])]):c.metric(label,val)
st.caption(f"{r['matches']} exact matches out of {len(groups)} reference groups · {r['ledger_count']} ledger rows · {r['bank_count']} bank rows")
page=st.radio('Workspace',['Overview','Transactions','Review workpaper','Closing balances','AI investigator','Benchmark','Reports'],horizontal=True,label_visibility='collapsed')
if page=='Overview':
    st.subheader('Reconciliation overview')
    a,b=st.columns([3,2]); df=pd.DataFrame(table_rows(r))
    if len(df):
        a.bar_chart(df['Status'].value_counts().rename_axis('Status').reset_index(name='Groups'),x='Status',y='Groups',horizontal=True,color='#277C84')
    b.markdown('**Control check**');b.write(f"{money(r['ledger_total_cents'])} + ({money(r['difference_cents'])}) = {money(r['bank_total_cents'])}")
    b.success('Movement bridge balances.');b.caption('Arithmetic completeness does not mean exceptions have been resolved.')
    b.metric('Marked reviewed',sum(v.get('status')=='Reviewed' for v in reviews.values()))
    st.subheader('Exceptions at a glance');show_table([{'Reference':g['reference'],'Exception':g['status'],'Difference ($)':g['difference_cents']/100,'Review':reviews.get(g['reference'],{}).get('status','Pending')} for g in exceptions])
elif page=='Transactions':
    st.subheader('Source transactions');a,b=st.columns(2);a.markdown('**General ledger**');a.dataframe(source(ledger),hide_index=True,use_container_width=True);b.markdown('**Bank statement**');b.dataframe(source(bank),hide_index=True,use_container_width=True)
    st.subheader('Matching results');show_table(table_rows(r))
elif page=='Review workpaper':
    st.subheader('Exception evidence and review')
    if not exceptions:st.info('No exceptions under this matching policy.')
    else:
        ref=st.selectbox('Select exception',[g['reference'] for g in exceptions]);g=next(g for g in exceptions if g['reference']==ref)
        st.markdown(f"**{g['status']} · {money(g['difference_cents'])} difference**")
        a,b=st.columns(2);a.caption('Ledger evidence');a.dataframe(source(g['ledger_rows']),hide_index=True,use_container_width=True);b.caption('Bank evidence');b.dataframe(source(g['bank_rows']),hide_index=True,use_container_width=True)
        st.info(g['review_action']);current=reviews.get(ref,{});states=['Pending','Investigating','Reviewed']
        with st.form('review-'+sig+'-'+ref):
            status=st.selectbox('Review status',states,index=states.index(current.get('status','Pending')))
            note=st.text_area('Reviewer note (fictional only)',value=current.get('note',''),max_chars=500)
            if st.form_submit_button('Save review',type='primary'):
                previous=current.get('status','Pending');reviews[ref]={'status':status,'note':note};events.append(review_event(ref,status,previous));st.success('Review saved for this session. No accounting records changed.')
    st.caption('Reviewed means marked reviewed by this demo user, not approved, resolved or audited. No identity verification or permanent audit log.')
    with st.expander('Session activity log'):show_table(events)
elif page=='Closing balances':
    st.subheader('Traditional bank reconciliation')
    if not sample:st.info('Closing balances require an opening balance, period cutoff and confirmed supporting evidence. This training workpaper is available for the built-in case only.')
    else:
        st.warning('Training scenario: assumes a $50,000 common opening balance and the specific confirmations below. These confirmations are fictional additions, not findings inferred from the raw files. Review statuses do not authorize them.')
        d=closing_case(); a,b=st.columns(2)
        a.markdown('**Bank side**');a.metric('Unadjusted bank balance',money(d['bank']));a.write('Less outstanding check: $450.00');a.write('Less confirmed bank duplicate: $650.00');a.metric('Adjusted bank balance',money(d['adjusted_bank']))
        b.markdown('**Book side**');b.metric('Unadjusted book balance',money(d['book']));b.write('Less underrecorded vendor expense: $10.00');b.write('Less bank service fee: $15.00');b.metric('Adjusted book balance',money(d['adjusted_book']))
        st.success(f"Illustrative remaining difference: {money(d['residual'])}")
        show_table([{'Reference':ref,'Side':side,'Adjustment':desc,'Signed amount ($)':amount/100,'Assumed support':support} for ref,side,desc,amount,support in CASE])
        st.subheader('Proposed adjusting journal entries');show_table([{'Reference':ref,'Account':account,'Debit ($)':dr/100,'Credit ($)':cr/100} for ref,account,dr,cr in JOURNAL]);st.caption('Only book-side corrections require entries in this scenario. No journal entry is posted. Account classification depends on confirmed supporting documents.')
elif page=='AI investigator':
    st.subheader('AI exception investigator');st.write('The live agent calls read-only tools to retrieve reconciliation results and source evidence. It cannot alter records.')
    st.markdown('**Public assistant · Guided questions**')
    st.caption('Interactive rule-based answers from the current fictional dataset, not live AI. No API cost.')
    if sample or size:
        q=st.selectbox('Ask about the reconciliation',QUESTIONS+('Inspect a specific exception',))
        ref=st.selectbox('Exception reference',[g['reference'] for g in exceptions]) if q=='Inspect a specific exception' and exceptions else None
        if q=='Inspect a specific exception' and not exceptions:st.info('There are no exceptions to inspect.')
        else:
            explanation,refs=answer(r,q,ref)
            with st.container(border=True):
                st.markdown(explanation)
                if refs:st.caption('Referenced groups: '+', '.join(refs[:20])+(' …' if len(refs)>20 else ''))
    else:st.info('The assistant is restricted to built-in or generated fictional datasets. Uploaded data stays outside AI requests.')
    if not sample:
        st.info('Live AI and the recorded AI example are available only for the built-in 11-reference case.');st.stop()
    st.markdown('**Public demo · Evidence-based review**')
    st.caption('The following is deterministic guidance, not a new AI response. No API cost.')
    show_table([{'Reference':g['reference'],'Finding':g['status'],'Difference ($)':g['difference_cents']/100,'Recommended next step':g['review_action']} for g in exceptions])
    with st.expander('Recorded AI demonstration · prior live run'):
        st.caption('Selected findings and tool activity transcribed from the owner’s successful December 23, 2026 test. This is a replay, not a new API request.')
        st.markdown("**R005 — Amount mismatch**\n\nLedger: -$240.00; bank: -$250.00. Verified difference: -$10.00. The AI recommended comparing the invoice, remittance and bank detail.\n\n**R008 — Duplicate reference**\n\nLedger: $650.00; bank: $1,300.00. Two bank rows share the same reference and amount. The AI recommended checking whether the repeat was legitimate or a duplicate.")
        st.text('get_exception_summary\nget_transaction_evidence: R005\nget_transaction_evidence: R006\nget_transaction_evidence: R007\nget_transaction_evidence: R008\nget_transaction_evidence: R011')
        st.caption('The recorded AI review did not authorize entries or confirm suspected causes.')
    st.markdown('**Live AI · Owner testing**')
    key=setting('OPENAI_API_KEY');model=setting('OPENAI_MODEL','gpt-5.4-mini');code=str(setting('OWNER_AI_CODE',''))
    enabled=bool(key and len(code)>=16 and str(setting('ENABLE_DEMO_AI','false')).lower()=='true')
    if not enabled:st.info('Live AI is disabled until the owner configures private credentials and a strong owner access code.')
    else:
        entered=st.text_input('Owner access code',type='password',key='owner_code_input')
        authorized=hmac.compare_digest(entered.encode(),code.encode())
        if authorized:
            if st.button('Investigate exceptions with AI',type='primary',use_container_width=True):
                allowed,reason=live_gate().reserve()
                if not allowed:st.warning(reason)
                else:
                    try:
                        with st.spinner('Retrieving verified evidence…'):
                            st.session_state['ai_result']=demo_ai(model,hashlib.sha256(key.encode()).hexdigest(),key)
                    except Exception:st.error('AI unavailable. Check model, credentials, credits or service status.')
            if 'ai_result' in st.session_state:
                memo,trace=st.session_state['ai_result'];st.markdown(memo)
                with st.expander('AI tool activity'):
                    for x in trace:st.text(x)
                st.caption('AI-generated review memo; may be cached. Human verification required.')
            st.markdown('**Ask the live accounting agent**')
            st.caption('Owner only · Fixed fictional case · No secrets or personal information. Questions are independent, not a persistent conversation.')
            with st.form('owner_question'):
                question=st.text_area('Your accounting question',max_chars=500,placeholder='Why might R008 need a bank-side adjustment rather than a journal entry?')
                ask=st.form_submit_button('Ask AI')
            if ask:
                if not question.strip():st.warning('Enter a question first.')
                else:
                    allowed,reason=live_gate().reserve()
                    if not allowed:st.warning(reason)
                    else:
                        try:
                            with st.spinner('Investigating your question…'):
                                st.session_state['chat_result']=(question,investigate(key,model,question))
                        except Exception:st.error('AI unavailable. Check credentials, credits or service status.')
            if 'chat_result' in st.session_state:
                asked,(response,trace)=st.session_state['chat_result']
                st.text(asked);st.markdown(response)
                with st.expander('Question tool activity'):
                    for x in trace:st.text(x)
                st.caption('AI-generated explanation; verify independently.')
        else:st.caption('Live requests are restricted to the project owner. Recruiters can explore the accounting workspace without credentials.')
        st.caption('Strong private access code, 12 jobs per running server process, 10-second cooldown, and at most 4 model requests per job. Process restarts reset the limit; this is not a billing cap. Disable live AI before public sharing for zero visitor API cost.')
elif page=='Benchmark':
    st.subheader('Performance and validation lab')
    st.write('Measure the deterministic engine against an independent, seeded answer key. Each synthetic fixture injects exactly 5% exception groups, split equally across five types.')
    st.caption('Accuracy is exact classification across reference groups. Precision and recall concern exception detection. Timings are medians of five engine-only runs after a warm-up, excluding parsing, file downloads, AI, and network latency.')
    if st.button('Run all three benchmarks',type='primary'):
        with st.spinner('Measuring reconciliation engine…'):
            st.session_state['benchmark_results']=run_suite(seed)
    if 'benchmark_results' in st.session_state:
        metrics=st.session_state['benchmark_results']
        display=pd.DataFrame([{'Reference groups':x['groups'],'Injected':x['injected'],'Flagged':x['flagged'],'False positives':x['fp'],'Missed':x['fn'],'Classification accuracy (%)':100*x['accuracy'],'Precision (%)':100*x['precision'],'Recall (%)':100*x['recall'],'Median engine (ms)':round(x['median_ms'],3),'Ledger rows':x['ledger_rows'],'Bank rows':x['bank_rows'],'Bridge balances':x['bridge_ok']} for x in metrics])
        a,b,c=st.columns(3);last=metrics[-1];a.metric('Largest test',f"{last['groups']:,} groups");b.metric('Classification accuracy',f"{100*last['accuracy']:.1f}%");c.metric('Exceptions detected',f"{last['tp']}/{last['injected']}")
        st.dataframe(display,hide_index=True,use_container_width=True)
        st.bar_chart(display,x='Reference groups',y='Median engine (ms)',color='#277C84')
        st.download_button('Download measured benchmark results',display.to_csv(index=False),'ReconAI_benchmark.csv','text/csv')
        st.caption('Results apply only to these synthetic fixtures, not real-world bank data or AI accuracy. Server timing varies. No manual time-savings claim is made.')
    if size:
        st.download_button('Download fixture answer key',pd.DataFrame([{'Reference':k,'Expected status':v} for k,v in truth.items()]).to_csv(index=False),'ReconAI_ground_truth.csv','text/csv')
else:
    st.subheader('Export review-ready workpapers')
    st.write('Excel workbook includes the transaction summary, matched and unmatched records, source evidence, review notes, session activity and (for the demo) an illustrative closing-balance workpaper and journal entries.')
    st.download_button('Download Excel reconciliation report',export_extended(r,reviews,events,sample),'ReconAI_report.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',type='primary',use_container_width=True)
    st.caption('Download before closing your browser; review notes and session activity are not permanently stored.')
st.divider();st.caption('ReconAI 3.0 · Independent AI-assisted educational portfolio project · Human review required')
