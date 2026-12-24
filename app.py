import os
import hashlib
import pandas as pd
import streamlit as st
from reconcile import (SAMPLE_BANK, SAMPLE_LEDGER, read_csv, read_file, reconcile,
                       sample_result, money, table_rows, export_report)
from agent import investigate

st.set_page_config(page_title='ReconAI | Bank Reconciliation',page_icon='📊',layout='wide')
st.markdown('''<style>
.block-container {max-width: 1160px; padding-top: 2.5rem;}
[data-testid="stMetric"] {border:1px solid rgba(130,140,150,.28); border-radius:12px; padding:16px;}
[data-testid="stMetricValue"] {font-size: 1.7rem;}
</style>''', unsafe_allow_html=True)

@st.cache_data(show_spinner=False, max_entries=1)
def demo_ai(model, key_fingerprint, _key):
    return investigate(_key, model)

def setting(name, default=''):
    try:
        return st.secrets.get(name, os.environ.get(name,default))
    except Exception:
        return os.environ.get(name,default)

def display_source(rows):
    return pd.DataFrame([{'Reference':x['reference'],'Date':x['date'],'Description':x['description'],'Amount ($)':x['cents']/100} for x in rows],columns=['Reference','Date','Description','Amount ($)'])

st.caption('RECONAI  /  ACCOUNTING AUTOMATION PORTFOLIO')
st.title('Bank reconciliation & exception review')
st.write('Compare transaction records, verify differences and prepare a review-ready audit trail.')
st.caption('Educational prototype • Fictional data only • Read-only controls')
with st.sidebar:
    st.header('Workspace')
    mode=st.radio('Data source',['Built-in fictional demo','Upload fictional files'])
    st.divider()
    st.markdown('**Matching policy**')
    st.write('A confirmed match requires a unique shared reference, identical signed amount and identical date. All other groups require review.')
    st.caption('Positive amounts = receipts; negative = payments. All amounts are USD.')
    st.divider()
    st.download_button('Sample ledger CSV', SAMPLE_LEDGER, 'ledger.csv','text/csv',use_container_width=True)
    st.download_button('Sample bank CSV', SAMPLE_BANK, 'bank.csv','text/csv',use_container_width=True)
    st.caption('No bank connection. No payment or ledger write access.')

if mode=='Built-in fictional demo':
    ledger,bank=read_csv(SAMPLE_LEDGER),read_csv(SAMPLE_BANK)
    signature='fixed-demo-v1'
else:
    st.info('Use fictional or anonymized practice files only. Uploaded files are processed by the app host, not sent to the AI feature. First sheet only, 2 MB and 2,000 rows per file. Use the sample column layout.')
    c1,c2=st.columns(2)
    lf=c1.file_uploader('General ledger',type=['csv','xlsx'],key='ledger')
    bf=c2.file_uploader('Bank transactions',type=['csv','xlsx'],key='bank')
    if not lf or not bf:
        st.stop()
    try:
        ledger,bank=read_file(lf.name,lf.getvalue()),read_file(bf.name,bf.getvalue())
        signature=hashlib.sha256(lf.getvalue()).hexdigest()+hashlib.sha256(bf.getvalue()).hexdigest()
    except Exception as e:
        st.error(f'Could not import files: {e}')
        st.stop()

with st.expander('1 / Inspect source transactions',expanded=True):
    c1,c2=st.columns(2)
    c1.markdown(f'**General ledger · {len(ledger)} rows**')
    c1.dataframe(display_source(ledger),hide_index=True,use_container_width=True,height=255)
    c2.markdown(f'**Bank statement · {len(bank)} rows**')
    c2.dataframe(display_source(bank),hide_index=True,use_container_width=True,height=255)

if st.button('Run reconciliation',type='primary',use_container_width=True):
    st.session_state['result']=reconcile(ledger,bank)
    st.session_state['signature']=signature
    st.session_state.pop('ai_result',None)
if st.session_state.get('signature')!=signature:
    st.caption('Run reconciliation to calculate the results for these records.')
    st.stop()
r=st.session_state['result']
st.success('Reconciliation calculated. All source rows are accounted for in the transaction-movement difference.')
st.subheader('2 / Reconciliation dashboard')
c1,c2,c3,c4=st.columns(4)
c1.metric('Ledger net movement',money(r['ledger_total_cents']))
c2.metric('Bank net movement',money(r['bank_total_cents']))
c3.metric('Bank minus ledger',money(r['difference_cents']))
c4.metric('Exception groups',r['exceptions'])
st.caption(f"{r['matches']} exact reference matches • {len(r['groups'])} total reference groups • Transaction movement, not ending balances.")
rows=table_rows(r)
summary=pd.DataFrame(rows,columns=['Reference','Status','Ledger ($)','Bank ($)','Bank minus ledger ($)','Ledger rows','Bank rows','Review action'])
if len(summary):
    counts=summary['Status'].value_counts().rename_axis('Status').reset_index(name='Groups')
    st.bar_chart(counts,x='Status',y='Groups',horizontal=True,color='#277C84')

st.subheader('3 / Exception workpaper')
only=st.checkbox('Show exceptions only',value=True)
visible=summary[summary['Status']!='Exact match'] if only else summary
st.dataframe(visible,hide_index=True,use_container_width=True,column_config={k:st.column_config.NumberColumn(k,format='%.2f') for k in ['Ledger ($)','Bank ($)','Bank minus ledger ($)']})
exceptions=[g for g in r['groups'] if g['status']!='Exact match']
if exceptions:
    ref=st.selectbox('Inspect supporting evidence', [g['reference'] for g in exceptions])
    g=next(g for g in exceptions if g['reference']==ref)
    st.markdown(f"**{g['status']} · {money(g['difference_cents'])} difference**")
    c1,c2=st.columns(2)
    c1.caption('Ledger evidence'); c1.dataframe(display_source(g['ledger_rows']),hide_index=True,use_container_width=True)
    c2.caption('Bank evidence'); c2.dataframe(display_source(g['bank_rows']),hide_index=True,use_container_width=True)
    st.write(g['review_action'])
else:
    st.info('No exceptions under the defined matching policy.')
with st.expander('Control check / movement bridge'):
    st.write(f"Ledger movement {money(r['ledger_total_cents'])} + signed difference {money(r['difference_cents'])} = bank movement {money(r['bank_total_cents'])}.")
    st.caption('This arithmetic bridge accounts for all differences. It does not resolve or authorize adjustments, nor does it establish ending bank or ledger balances.')
st.download_button('Download Excel reconciliation report',export_report(r),'ReconAI_report.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',use_container_width=True)

st.subheader('4 / AI exception investigator')
st.write('The optional AI agent uses read-only tools to retrieve verified exception summaries and source evidence, then prepares an investigation memo. It cannot alter records.')
key=setting('OPENAI_API_KEY')
model=setting('OPENAI_MODEL','gpt-5.4-mini')
if mode!='Built-in fictional demo':
    st.info('Live AI is restricted to the built-in fictional dataset. Uploaded data is never included in the AI request.')
elif not key or str(setting('ENABLE_DEMO_AI','false')).lower()!='true':
    st.info('Live AI is not configured. The accounting engine and rule-based investigation guidance above are fully functional. The project owner can enable AI in private app secrets.')
else:
    st.caption('Live AI uses a bounded tool-calling workflow. Results may be reused from the server cache for the fixed sample; verify all recommendations.')
    if st.button('Investigate exceptions with AI',use_container_width=True):
        try:
            with st.spinner('Reviewing verified source evidence…'):
                st.session_state['ai_result']=demo_ai(model,hashlib.sha256(key.encode()).hexdigest(),key)
        except Exception:
            st.error('AI investigation unavailable. Check the configured model, credentials, credits or service status. Rule-based results are still available.')
    if 'ai_result' in st.session_state:
        memo,trace=st.session_state['ai_result']
        st.markdown(memo)
        with st.expander('AI tool activity'):
            for name in trace: st.text(name)
        st.caption('AI-generated review memo; not an audit opinion or an approved journal entry.')
st.divider()
st.caption('ReconAI · Independent educational portfolio project · Human review required')
