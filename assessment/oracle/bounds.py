"""Upper bounds on every value CBTRN02C computes from the sample data, against the field sizes.

A running balance starts at its file value and changes only by DALYTRAN-AMT, so in any order
|value| <= max |start value| + sum of |DALYTRAN-AMT| over all 300 records.
WS-TEMP-BAL = cycle credit - cycle debit + amount (CBTRN02C.cbl:403-405), so
|WS-TEMP-BAL| <= max(|credit start| + |debit start|) + sum |amount|.
If every bound is below the field's capacity, no statement can overflow on any compiler.
Run from the repo root:  python3 -I assessment/oracle/bounds.py
"""
import sys
from decimal import Decimal
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'assessment/scripts'))
from overlimit_bound import zoned  # noqa: E402

D, O = ROOT / 'app/data/ASCII', ROOT / 'assessment/oracle/out/cbtrn02c'
amts = [zoned(l[132:143], 2) for l in open(D / 'dailytran.txt')]
acct = [l.rstrip('\n') for l in open(D / 'acctdata.txt')]
tcat = [l.rstrip('\r\n') for l in open(D / 'tcatbal.txt')]
o_acct = [l.rstrip('\n') for l in open(O / 'acctdata.txt')]
o_tcat = [l.rstrip('\n') for l in open(O / 'tcatbal.txt')]
S = sum(abs(a) for a in amts)
C9, C10 = Decimal('999999999.99'), Decimal('9999999999.99')


def mx(recs, a, b):
    return max(abs(zoned(r[a:b], 2)) for r in recs)


rows = [  # field, capacity, bound, oracle final max
    ('ACCT-CURR-BAL', C10, mx(acct, 12, 24) + S, mx(o_acct, 12, 24)),
    ('ACCT-CURR-CYC-CREDIT', C10, mx(acct, 78, 90) + S, mx(o_acct, 78, 90)),
    ('ACCT-CURR-CYC-DEBIT', C10, mx(acct, 90, 102) + S, mx(o_acct, 90, 102)),
    ('TRAN-CAT-BAL', C9, mx(tcat, 17, 28) + S, mx(o_tcat, 17, 28)),
    ('WS-TEMP-BAL', C9, max(abs(zoned(r[78:90], 2)) + abs(zoned(r[90:102], 2)) for r in acct) + S, 'internal'),
    ('WS-TRANSACTION-COUNT', Decimal(999999999), Decimal(len(amts)), 'internal'),
    ('WS-REJECT-COUNT', Decimal(999999999), Decimal(len(amts)), 'internal'),   # rejects <= records
]
print(f'records {len(amts)}; sum |DALYTRAN-AMT| {S}; max |DALYTRAN-AMT| {max(abs(a) for a in amts)}')
for name, cap, bound, final in rows:
    print(f'{name:22} capacity {cap:>14} | bound {bound:>10} | oracle final max {final} | '
          f'{"below capacity" if bound < cap else "CAN OVERFLOW"}')
print('size error possible:', any(bound >= cap for _, cap, bound, _ in rows))
