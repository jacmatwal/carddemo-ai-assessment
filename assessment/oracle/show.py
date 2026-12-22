"""Print decoded fields from an oracle output.

Usage (from the repo root):
  python3 -I assessment/oracle/show.py <output name> acct <ACCT-ID> ...
  python3 -I assessment/oracle/show.py <output name> tcat <TRAN-CAT-KEY> ...
<output name> is a folder under assessment/oracle/out (cbtrn02c, prefix2, f1_upto154, ...).
Offsets: ACCOUNT-RECORD (CVACT01Y.cpy), TRAN-CAT-BAL-RECORD (CVTRA01Y.cpy).
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'assessment/scripts'))
from overlimit_bound import zoned  # noqa: E402

out, kind, keys = ROOT / 'assessment/oracle/out' / sys.argv[1], sys.argv[2], sys.argv[3:]
if kind == 'acct':
    recs = {l[:11]: l for l in open(out / 'acctdata.txt')}
    for k in keys:
        r = recs[k]
        print(f"account {k}: balance {zoned(r[12:24], 2)} limit {zoned(r[24:36], 2)} "
              f"cycle credit {zoned(r[78:90], 2)} cycle debit {zoned(r[90:102], 2)}")
elif kind == 'tcat':
    recs = {l[:17]: l for l in open(out / 'tcatbal.txt')}
    for k in keys:
        print(f"TCATBAL {k}: balance {zoned(recs[k][17:28], 2)}")
