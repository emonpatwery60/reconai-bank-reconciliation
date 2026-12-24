"""Reproducible synthetic fixtures and measured reconciliation-only benchmarks."""
from datetime import date, timedelta
from random import Random
from io import StringIO
from csv import writer
from statistics import median
from time import perf_counter_ns
from reconcile import read_csv, reconcile, COLUMNS

SIZES = (100, 500, 1000)
KINDS = ('Amount mismatch', 'Date difference', 'Ledger only', 'Duplicate reference', 'Bank only')

def fixture(size, seed=42):
    if size not in SIZES:
        raise ValueError('Choose 100, 500 or 1,000 reference groups.')
    rng = Random(seed)
    ids = list(range(size)); rng.shuffle(ids)
    # Independent ground truth is assigned before generating either source.
    injected = {i: KINDS[j % len(KINDS)] for j, i in enumerate(ids[:size//20])}
    ledger, bank, truth = [], [], {}
    for i in range(size):
        ref = f'B{i+1:04d}'
        status = injected.get(i, 'Exact match'); truth[ref] = status
        day = date(2026,12,1) + timedelta(days=rng.randrange(25))
        desc = rng.choice(('Customer receipt','Vendor payment','Operating expense','Card settlement'))
        amount = rng.randrange(500, 150001) * (1 if desc in ('Customer receipt','Card settlement') else -1)
        if status == 'Bank only': desc, amount = 'Bank service fee', -rng.randrange(500,5001)
        def row(d, cents):
            return (ref, d.isoformat(), desc, f'{cents/100:.2f}')
        if status != 'Bank only': ledger.append(row(day,amount))
        if status != 'Ledger only':
            bank.append(row(day + timedelta(days=2 if status=='Date difference' else 0), amount + (125 if status=='Amount mismatch' else 0)))
            if status=='Duplicate reference': bank.append(row(day,amount))
    rng.shuffle(ledger); rng.shuffle(bank)
    def csv_text(rows):
        out=StringIO(); w=writer(out,lineterminator='\n');w.writerow(COLUMNS);w.writerows(rows);return out.getvalue()
    return csv_text(ledger),csv_text(bank),truth

def score(result, truth):
    actual={g['reference']:g['status'] for g in result['groups']}
    expected_ex={r for r,s in truth.items() if s!='Exact match'}
    actual_ex={r for r,s in actual.items() if s!='Exact match'}
    tp=len(expected_ex & actual_ex); fp=len(actual_ex-expected_ex); fn=len(expected_ex-actual_ex)
    all_refs=set(truth)|set(actual)
    correct=sum(r in truth and r in actual and truth[r]==actual[r] for r in all_refs)
    return {'groups':len(truth),'injected':len(expected_ex),'flagged':len(actual_ex),'tp':tp,'fp':fp,'fn':fn,'correct':correct,
            'accuracy':correct/len(all_refs) if all_refs else None,'precision':tp/(tp+fp) if tp+fp else None,'recall':tp/(tp+fn) if tp+fn else None,
            'bridge_ok':sum(g['difference_cents'] for g in result['groups'])==result['difference_cents']}

def benchmark(ledger,bank,truth,repeats=5):
    if not 1<=repeats<=10: raise ValueError('Invalid repeat count')
    reconcile(ledger,bank) # warm-up excluded
    elapsed=[]
    for _ in range(repeats):
        start=perf_counter_ns(); result=reconcile(ledger,bank);elapsed.append((perf_counter_ns()-start)/1e6)
    return {**score(result,truth),'median_ms':median(elapsed),'runs':repeats,'ledger_rows':len(ledger),'bank_rows':len(bank)}

def run_suite(seed=42):
    return [benchmark(read_csv(l),read_csv(b),truth) for size in SIZES for l,b,truth in [fixture(size,seed)]]
