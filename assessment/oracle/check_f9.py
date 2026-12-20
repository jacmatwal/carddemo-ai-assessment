"""Check finding F9 (03-business-rules.md) against the CBACT04C oracle run.

F9: CBACT04C never performs 1050-UPDATE-ACCOUNT for the last account in TCATBAL key order,
so that account gets no interest added to ACCT-CURR-BAL and no cycle reset.
Inputs to CBACT04C: out/cbtrn02c/acctdata.txt and tcatbal.txt. Outputs: out/cbact04c/.
For every account this prints whether 1050 ran (cycle totals zeroed and balance + interest),
with the interest taken from the oracle's own SYSTRAN records and, independently, recomputed
from TCATBAL x DISCGRP rate / 1200 truncated to 2 decimals (CBACT04C.cbl:464-465).
Run from the repo root:  python3 -I assessment/oracle/check_f9.py
"""
import sys
from decimal import Decimal, ROUND_DOWN
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'assessment/scripts'))
from overlimit_bound import zoned  # noqa: E402

O = ROOT / 'assessment/oracle/out'
rd = lambda p: [l.rstrip('\r\n') for l in open(p)]  # noqa: E731
before = {l[:11]: l.ljust(300) for l in rd(O / 'cbtrn02c/acctdata.txt')}
after = {l[:11]: l.ljust(300) for l in rd(O / 'cbact04c/acctdata.txt')}
tcat = sorted(l.ljust(50) for l in rd(O / 'cbtrn02c/tcatbal.txt'))
disc = {l[:16]: zoned(l[16:22], 2) for l in rd(ROOT / 'app/data/ASCII/discgrp.txt')}
systran = [l.ljust(350) for l in rd(O / 'cbact04c/systran.txt')]
rc = int((O / 'cbact04c/rc.txt').read_text())
xref = {l[25:36]: l[:16] for l in rd(ROOT / 'app/data/ASCII/cardxref.txt')}  # account -> card

# interest per account from the oracle's SYSTRAN (TRAN-CARD-NUM -> account)
card_acct = {v: k for k, v in xref.items()}
sys_int = {}
for r in systran:
    a = card_acct[r[262:278]]
    sys_int[a] = sys_int.get(a, Decimal(0)) + zoned(r[132:143], 2)

# interest per account recomputed independently
calc_int, n_calc = {}, 0
for r in tcat:
    a, typ, cat, bal = r[:11], r[11:13], r[13:17], zoned(r[17:28], 2)
    grp = before[a][112:122]                                  # ACCT-GROUP-ID, bytes 113-122 (CVACT01Y.cpy:16)
    rate = disc.get(grp + typ + cat, disc.get('DEFAULT   ' + typ + cat))
    if rate:                                                  # CBACT04C.cbl:214 IF DIS-INT-RATE NOT = 0
        n_calc += 1
        calc_int[a] = calc_int.get(a, Decimal(0)) + (bal * rate / 1200).quantize(Decimal('0.01'), ROUND_DOWN)

accts = sorted({r[:11] for r in tcat})
last = accts[-1]
print(f"RC {rc}; TCATBAL records {len(tcat)}; accounts {len(accts)}; last account in key order {last}")
print(f"SYSTRAN records: oracle {len(systran)}, recomputed {n_calc}; "
      f"interest per account equal: {all(sys_int.get(a, 0) == calc_int.get(a, 0) for a in accts)}")
updated, not_updated = [], []
for a in accts:
    b, f = before[a], after[a]
    bal_b, bal_a = zoned(b[12:24], 2), zoned(f[12:24], 2)
    cyc_b = (zoned(b[78:90], 2), zoned(b[90:102], 2))
    cyc_a = (zoned(f[78:90], 2), zoned(f[90:102], 2))
    ran = cyc_a == (0, 0) and bal_a == bal_b + sys_int.get(a, 0)
    same = f == b
    (updated if ran else not_updated).append(a)
    if a == last or not ran:
        print(f"account {a}: 1050 ran: {ran}; record unchanged: {same}; balance {bal_b} -> {bal_a}; "
              f"interest in SYSTRAN {sys_int.get(a, 0)}; cycle credit/debit {cyc_b} -> {cyc_a}")
print(f"accounts updated by 1050: {len(updated)}; not updated: {not_updated}")
print("F9", "CONFIRMED" if not_updated == [last] else "REFUTED")
