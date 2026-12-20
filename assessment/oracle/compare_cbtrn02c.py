"""Compare the CBTRN02C oracle run (GnuCOBOL) with the agent's trace (C20 in 03-business-rules.md).

Oracle: assessment/oracle/out/cbtrn02c/, written by run_cbtrn02c.sh from the unmodified program.
Trace:  assessment/scripts/trace_sample.py, loaded with runpy so its code is used as it is;
        its printed report is suppressed here.
Each check prints MATCH or MISMATCH with the numbers on both sides.
Run from the repo root:  python3 -I assessment/oracle/compare_cbtrn02c.py [output name or path]
"""
import contextlib
import io
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'assessment/scripts'))
from overlimit_bound import zoned  # noqa: E402

ARG = sys.argv[1] if len(sys.argv) > 1 else 'cbtrn02c'                  # output name, or a path to a copy
OUT = Path(ARG) if '/' in ARG else ROOT / 'assessment/oracle/out' / ARG
DATA = ROOT / 'app/data/ASCII'

with contextlib.redirect_stdout(io.StringIO()):
    t = runpy.run_path(str(ROOT / 'assessment/scripts/trace_sample.py'))
rows, t_acct, t_tcat = t['rows'], t['acct'], t['tcat']

daily = [l.rstrip('\n') for l in open(DATA / 'dailytran.txt')]
line_of = {rec[:16]: n for n, rec in enumerate(daily, 1)}               # TRAN-ID -> line (IDs unique, C14)
sysout = (OUT / 'sysout.txt').read_text().splitlines()
rc = int((OUT / 'rc.txt').read_text())
rejs = [l.rstrip('\n') for l in open(OUT / 'dalyrejs.txt')]
tran = [l.rstrip('\n').ljust(350) for l in open(OUT / 'transact.txt')]
o_acct = {l[:11]: l.rstrip('\n').ljust(300) for l in open(OUT / 'acctdata.txt')}
o_tcat = {l[:17]: l.rstrip('\n').ljust(50) for l in open(OUT / 'tcatbal.txt')}
in_acct = {l[:11]: l.rstrip('\n').ljust(300) for l in open(DATA / 'acctdata.txt')}
in_tcat = {l[:17]: l.rstrip('\r\n').ljust(50) for l in open(DATA / 'tcatbal.txt')}

results = []


def check(name, oracle, trace, ok=None):
    ok = (oracle == trace) if ok is None else ok
    results.append(ok)
    print(f"{'MATCH   ' if ok else 'MISMATCH'} | {name} | oracle: {oracle} | trace: {trace}")


def sysout_count(label):
    return int(next(l for l in sysout if l.startswith(label)).split(':')[1])


t_rej = [r for r in rows if r['reason']]
t_post = [r for r in rows if not r['reason']]
check('records processed (SYSOUT)', sysout_count('TRANSACTIONS PROCESSED'), len(rows))
check('records rejected (SYSOUT)', sysout_count('TRANSACTIONS REJECTED'), len(t_rej))
check('reject records written (DALYREJS)', len(rejs), len(t_rej))
check('records posted (TRANSACT records)', len(tran), len(t_post))
check('return code', rc, 4 if t_rej else 0)

o_rej = [(line_of[r[:16]], int(r[350:354])) for r in rejs]
check('rejected lines and reasons, in order', o_rej == [(r['line'], r['reason']) for r in t_rej], True)
check('every captured record has its full length (430 / 350 / 300 / 50 bytes)',
      {len(r) for r in rejs} | {len(l.rstrip(chr(10))) for f in ('transact', 'acctdata', 'tcatbal') for l in open(OUT / f'{f}.txt')},
      {430, 350, 300, 50})
check('reject record bytes 1-350 = the daily record', sum(r[:350] == daily[line_of[r[:16]] - 1] for r in rejs), len(rejs))
check('reject trailer, all 80 bytes (O1: 4-digit reason + 76-byte description)', sorted({r[350:] for r in rejs}),
      ['0102' + 'OVERLIMIT TRANSACTION'.ljust(76)])
xref = {l[:16]: l[25:36] for l in open(DATA / 'cardxref.txt')}           # card -> account
check('accounts with a reject', len({xref[r[262:278]] for r in rejs}), len({r['acct'] for r in t_rej}))

check('posted TRAN-IDs (set)', {r[:16] for r in tran} == {r['id'] for r in t_post}, True)
check('TRANSACT bytes 1-304 = daily record bytes 1-304 (P6)',
      sum(r[:304] == daily[line_of[r[:16]] - 1][:304] for r in tran), len(tran))
ts = {r[304:330] for r in tran}
check('TRAN-PROC-TS is a DB2-style timestamp (P6)',
      all(len(x) == 26 and x[4] == '-' and x[10] == '-' and x[13] == '.' for x in ts), True)
print(f"         | TRAN-PROC-TS sample: {sorted(ts)[0]!r}; TRANSACT FILLER (331-350) values: {sorted({r[330:] for r in tran})!r}")

fields = {'ACCT-CURR-BAL': (12, 24, 'bal'), 'ACCT-CURR-CYC-CREDIT': (78, 90, 'cc'), 'ACCT-CURR-CYC-DEBIT': (90, 102, 'cd')}
for name, (a, b, k) in fields.items():
    diff = [i for i in o_acct if zoned(o_acct[i][a:b], 2) != t_acct[i][k]]
    check(f'{name} per account, 50 accounts', f'{50 - len(diff)} equal', '50 equal', not diff)
    for i in diff[:5]:
        print(f"         |   account {i}: oracle {zoned(o_acct[i][a:b], 2)} trace {t_acct[i][k]}")
changed = sorted({p for i in o_acct for p in range(300) if o_acct[i][p] != in_acct[i][p]})
outside = [p + 1 for p in changed if not any(a <= p < b for a, b, _ in fields.values())]
check('ACCOUNT bytes changed outside the three fields', outside, [])

check('TCATBAL keys (set)', set(o_tcat) == set(t_tcat), True)
check('TCATBAL record count', len(o_tcat), len(t_tcat))
diff = [k for k in o_tcat if zoned(o_tcat[k][17:28], 2) != t_tcat[k][1]]
check('TRAN-CAT-BAL per key', f'{len(o_tcat) - len(diff)} equal', f'{len(t_tcat)} equal', not diff)
for k in diff[:5]:
    print(f"         |   key {k}: oracle {zoned(o_tcat[k][17:28], 2)} trace {t_tcat[k][1]}")
created = [k for k in o_tcat if k not in in_tcat]
print(f"         | FILLER (bytes 29-50) of the {len(created)} records created in the run: "
      f"{sorted({o_tcat[k][28:] for k in created})!r}")
check('TCATBAL file records: bytes other than the balance unchanged',
      sum(o_tcat[k][:17] + o_tcat[k][28:] == in_tcat[k][:17] + in_tcat[k][28:] for k in in_tcat), len(in_tcat))

creates = [l.split(':')[1].split('..')[0].strip() for l in sysout if l.startswith('TCATBAL record not found')]
t_creates = []
for r in t_post:
    if r.get('tcat') == 'create':
        rec = daily[r['line'] - 1]
        t_creates.append(r['acct'] + rec[16:18] + rec[18:22])
check('SYSOUT "TCATBAL record not found" keys, in order', creates == t_creates, True)
check('number of create messages / first key', (len(creates), creates[0]), (len(t_creates), t_creates[0]))

r155 = next(r for r in rows if r['line'] == 155)
o155 = dict(o_rej).get(155, 0)
check('F1: dailytran.txt line 155 reason', o155, r155['reason'])

print(f"\n{sum(results)} MATCH, {len(results) - sum(results)} MISMATCH")
sys.exit(0 if all(results) else 1)
