"""Hand-authored adversarial fixtures. Expected labels are specified independently."""
from reconcile import read_csv, reconcile
from benchmark import benchmark
from io import StringIO
from csv import writer

# A row = reference, date, description, signed dollars. Two dates are in same period.
D='2026-12-10'; E='2026-12-11'
def row(ref, amount, day=D, desc='Fictional receipt/payment'):return (ref,day,desc,amount)

def challenge_cases():
    return [
      ('Repeated amounts / reference collision',
       [row('A',100),row('B',100),row('C',100),row('D',-100)],
       [row('A',100),row('B',100),row('X',100),row('D',100)],
       {'A':'Exact match','B':'Exact match','C':'Ledger only','X':'Bank only','D':'Amount mismatch'},
       'Equal amounts with different references are not silently paired; sign reversal is flagged.'),
      ('Split settlement / reused reference',
       [row('SPLIT',120),row('REUSED',60),row('REUSED',40),row('OK',30)],
       [row('SPLIT',70),row('SPLIT',50),row('REUSED',100),row('OK',30)],
       {'SPLIT':'Duplicate reference','REUSED':'Duplicate reference','OK':'Exact match'},
       'Matching group totals do not establish a unique match; no automatic split allocation.'),
      ('Offsetting errors / zero net difference',
       [row('P',100),row('Q',200),row('T',-20),row('M',30)],
       [row('P',110),row('Q',190),row('T',-20,E),row('M',30)],
       {'P':'Amount mismatch','Q':'Amount mismatch','T':'Date difference','M':'Exact match'},
       'A zero net difference can conceal offsetting errors and timing exceptions.'),
      ('Duplicate priority / literal reference characters',
       [row('DUP',10),row('DUP',15),row('A*',10),row('A?',10),row('A~',10),row('BOTH',20)],
       [row('A*',10),row('A?',10),row('A~',10),row('BOTH',21,E)],
       {'DUP':'Duplicate reference','A*':'Exact match','A?':'Exact match','A~':'Exact match','BOTH':'Amount mismatch'},
       'Duplicate takes priority over missing side; amount over date; wildcard characters are literal.'),
      ('Cutoff and one-cent differences',
       [row('CUT',-12.34,'2026-12-31'),row('CENT',10.00),row('FEE',-2.50),row('ZERO',0)],
       [row('CUT',-12.34,'2027-01-01'),row('CENT',10.01),row('FEE',-2.50),row('ZERO',0)],
       {'CUT':'Date difference','CENT':'Amount mismatch','FEE':'Exact match','ZERO':'Exact match'},
       'Cutoff requires human verification; exact integer-cent comparison detects a one-cent error.')]

def csv_text(rows):
    o=StringIO();w=writer(o,lineterminator='\n');w.writerow(['reference','date','description','amount']);w.writerows(rows);return o.getvalue()

def run_challenges():
    out=[]
    for name,l,b,t,why in challenge_cases():
        ledger,bank=read_csv(csv_text(l)),read_csv(csv_text(b));r=reconcile(ledger,bank);m=benchmark(ledger,bank,t)
        out.append(dict(case=name,**m,net_difference=r['difference_cents']/100,why=why))
    return out
