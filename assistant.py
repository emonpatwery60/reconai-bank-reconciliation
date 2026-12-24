"""Public, deterministic evidence assistant and bounded owner-only live integration helpers."""
from threading import Lock
from time import monotonic
from reconcile import money

QUESTIONS = ('Explain the net difference','What should I investigate first?','Which items could be timing differences?','Which items might require journal entries?','How does the matching policy work?')

def answer(result, question, reference=None):
    ex=[g for g in result['groups'] if g['status']!='Exact match']
    if reference:
        g=next((g for g in ex if g['reference']==reference),None)
        if not g:return 'No exception with that reference.',[]
        return (f"**{g['reference']} — {g['status']}**\n\nLedger: {money(g['ledger_cents'])}; bank: {money(g['bank_cents'])}; bank less ledger: {money(g['difference_cents'])}. Source rows: {g['ledger_count']} ledger / {g['bank_count']} bank.\n\n**Next step:** {g['review_action']} This is not a confirmed cause or approved adjustment.",[g['reference']])
    if question==QUESTIONS[0]:
        return (f"Bank movement **{money(result['bank_total_cents'])}** minus ledger movement **{money(result['ledger_total_cents'])}** equals **{money(result['difference_cents'])}**. There are {len(ex)} exception groups. Their signed differences sum to the net difference; zero-dollar timing exceptions still need review. This is a movement bridge, not proof of a fully reconciled ending balance.",[g['reference'] for g in ex])
    if question==QUESTIONS[4]:
        return ('A confirmed rule-based match requires a unique shared reference, identical signed amount and identical date. Duplicate references take priority over missing-side, amount or date checks. An exact match is not independent evidence that a transaction was authorized.',[])
    if question==QUESTIONS[1]:
        selected=sorted(ex,key=lambda g:abs(g['difference_cents']),reverse=True)[:5]
        intro='Start with the largest absolute differences (a simple triage heuristic, not a formal materiality or fraud assessment).'
    elif question==QUESTIONS[2]:
        selected=[g for g in ex if g['status'] in ('Date difference','Ledger only')][:10];intro='Potential timing items, subject to cutoff and subsequent clearing evidence.'
    elif question==QUESTIONS[3]:
        selected=[g for g in ex if g['status'] in ('Bank only','Amount mismatch')][:10];intro='These may require book-side corrections if source evidence confirms them. Do not post entries based on classification alone.'
    else:return 'Choose a listed question or a specific exception.',[]
    return intro+'\n\n'+('\n'.join(f"- {g['reference']}: {g['status']} ({money(g['difference_cents'])}). {g['review_action']}" for g in selected) if selected else 'No groups meet this filter.'),[g['reference'] for g in selected]

class JobGate:
    """Process-local budget guard; resets on restart, not an API billing cap."""
    def __init__(self,limit=12,cooldown=10,clock=monotonic):
        self.limit=limit;self.cooldown=cooldown;self.clock=clock;self.count=0;self.last=None;self.lock=Lock()
    def reserve(self):
        with self.lock:
            now=self.clock()
            if self.count>=self.limit:return False,'Live job allowance reached for this server process.'
            if self.last is not None and now-self.last<self.cooldown:return False,'Wait a few seconds between live requests.'
            self.count+=1;self.last=now;return True,''
