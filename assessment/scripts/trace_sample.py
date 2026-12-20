"""Expected CBTRN02C outcome for each record of the repo sample data, in file order.

Models the rules in assessment/03-business-rules.md as the agent read them from the code:
V1 card in XREF (100), V2 account exists (101), V3 over-limit (102), V4 expiry (103, overwrites 102),
then for posted records P2/P3 category balance create/update, P4 current balance, P5 cycle credit/debit.
DALYTRAN is sequential, so file order is processing order.

This finds test cases. It is not CBTRN02C and not the Day 5-6 rebuild. Its results are the
agent's reading of the code (Inference (High)), not output of the COBOL program.
Run from the repo root:  python3 -I assessment/scripts/trace_sample.py
"""
import sys
from decimal import Decimal
from pathlib import Path

sys.dont_write_bytecode = True                  # keep the repo free of __pycache__
sys.path.insert(0, str(Path(__file__).parent))
from overlimit_bound import D, zoned, main as bound_main  # noqa: E402

xref = {l[0:16]: l[25:36] for l in open(D + 'cardxref.txt')}             # card -> XREF-ACCT-ID
acct = {}
for n, l in enumerate(open(D + 'acctdata.txt'), 1):
    acct[l[0:11]] = dict(line=n, bal=zoned(l[12:24], 2), limit=zoned(l[24:36], 2), exp=l[58:68],
                         cc=zoned(l[78:90], 2), cd=zoned(l[90:102], 2))
tcat = {l[0:17]: ['file', zoned(l[17:28], 2)] for l in open(D + 'tcatbal.txt')}  # key -> [origin, TRAN-CAT-BAL]

rows, first_on_acct = [], set()
for n, l in enumerate(open(D + 'dailytran.txt'), 1):
    tid, typ, cat, amt, card, orig = l[0:16], l[16:18], l[18:22], zoned(l[132:143], 2), l[262:278], l[278:304]
    r = dict(line=n, id=tid, amt=amt, reason=0, acct=xref.get(card))
    a = r['acct']
    r['first'] = a not in first_on_acct
    first_on_acct.add(a)
    if a is None:
        r['reason'] = 100                                               # V1
    elif a not in acct:
        r['reason'] = 101                                               # V2
    else:
        s = acct[a]
        r['temp'] = s['cc'] - s['cd'] + amt                             # V3 as coded
        r['net'] = s['cc'] + s['cd'] + amt                              # F1 alternative, same prior state
        r['limit'] = s['limit']
        if not s['limit'] >= r['temp']:
            r['reason'] = 102
        if not s['exp'] >= orig[:10]:
            r['reason'] = 103                                           # V4, overwrites 102
    if r['reason'] == 0:
        key = a + typ + cat                                             # P1
        if key in tcat:
            r['tcat'] = 'update ' + tcat[key][0]                        # P3 (record from file or created this run)
            tcat[key][1] += amt
        else:
            r['tcat'] = 'create'                                        # P2
            tcat[key] = ['run', amt]
        s['bal'] += amt                                                 # P4
        if amt >= 0:
            s['cc'] += amt                                              # P5
        else:
            s['cd'] += amt
    rows.append(r)

rej = [r for r in rows if r['reason']]
reasons = {c: sum(r['reason'] == c for r in rej) for c in sorted({r['reason'] for r in rej})}
print(f"records: {len(rows)}; posted: {len(rows) - len(rej)}; rejected: {len(rej)} "
      f"in {len({r['acct'] for r in rej})} accounts; by reason: {reasons}; expected RETURN-CODE: {4 if rej else 0}")
for r in rej:
    print(f"  reject line {r['line']} id {r['id']} acct {r['acct']} reason {r['reason']} "
          f"amt {r['amt']} temp {r['temp']} limit {r['limit']} first-on-acct {r['first']} "
          f"net-formula-passes {r['limit'] >= r['net']}")
print("rejected accounts within the static bound (C12):", {r['acct'] for r in rej} <= set(bound_main()))
print("rejects that pass the net formula CREDIT + DEBIT + AMT, same prior state (F1):",
      sum(r['limit'] >= r['net'] for r in rej))
print("records with WS-TEMP-BAL equal to the limit:", sum('temp' in r and r['temp'] == r['limit'] for r in rows),
      "; credits (amount < 0) rejected:", sum(r['amt'] < 0 for r in rej),
      "; TCATBAL creates:", sum(r.get('tcat') == 'create' for r in rows),
      "; TCATBAL updates:", sum(str(r.get('tcat', '')).startswith('update') for r in rows))


def first(pred, label):
    r = next((r for r in rows if pred(r)), None)
    print(f"{label}: " + (f"line {r['line']} id {r['id']} acct {r['acct']} amt {r['amt']}" if r else "none"))


posted = lambda r: r['reason'] == 0  # noqa: E731
first(posted, 'first posted')
first(lambda r: posted(r) and r['amt'] < 0, 'first posted negative amount')
first(lambda r: posted(r) and r.get('tcat') == 'create', 'first TCATBAL create')
first(lambda r: posted(r) and r.get('tcat') == 'update file', 'first TCATBAL update of a file record')
first(lambda r: posted(r) and r.get('tcat') == 'update run', 'first TCATBAL update of a record created this run')
first(lambda r: posted(r) and r['line'] > 1 and rows[r['line'] - 2]['reason'], 'first posted record right after a reject')
print("max |WS-TEMP-BAL|:", max(abs(r['temp']) for r in rows if 'temp' in r),
      "; max |TRAN-CAT-BAL|:", max(abs(v[1]) for v in tcat.values()),
      "; max |ACCT-CURR-BAL|:", max(abs(s['bal']) for s in acct.values()))
