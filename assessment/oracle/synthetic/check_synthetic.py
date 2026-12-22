"""Print the outcome of each synthetic case under each compiler setting.

Reads out/compiler/<setting>/synthetic/ (made by run_compiler_check.sh).
Usage: python3 -I check_synthetic.py
"""
from decimal import Decimal
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'out' / 'compiler'
SETTINGS = ['std-ibm', 'std-mvs', 'std-default', 'ibm-defaultbyte0']
POS, NEG = '{ABCDEFGHI', '}JKLMNOPQR'


def unzoned(t):
    last = t[-1]
    if last in NEG:
        return -Decimal(t[:-1] + str(NEG.index(last))) / 100
    if last in POS:
        return Decimal(t[:-1] + str(POS.index(last))) / 100
    return 'not numeric: ' + repr(t)


def lines(p):
    return [l.rstrip('\n') for l in open(p, encoding='latin-1')]


def filler(t):
    return 'spaces' if set(t) == {' '} else 'X00' if set(t) == {'\0'} else repr(t)


rows = []
for s in SETTINGS:
    d = OUT / s / 'synthetic'
    rej = {l[:16]: l[350:354] for l in lines(d / 'dalyrejs.txt')}
    tran = {l[:16]: l for l in lines(d / 'transact.txt')}
    acct = {l[:11]: l for l in lines(d / 'acctdata.txt')}
    tcat = {l[:17]: l for l in lines(d / 'tcatbal.txt')}
    a = lambda n, lo, hi: unzoned(acct[f'{n:011d}'][lo:hi])
    t = lambda n, typ: tcat.get(f'{n:011d}{typ}0001')
    out = {
        'RC': open(d / 'rc.txt').read().strip(),
        'rejected (reason)': ', '.join(f'{k[5:].lstrip("0")} ({v})' for k, v in rej.items()),
        'P2-init: FILLER of TCATBAL 1/01/0001': filler(t(1, '01')[28:]),
        'P2-left: FILLER of TCATBAL 2/02/0001': filler(t(2, '02')[28:]),
        'D3a: case 5 posted': 'SYNTH00000000005' in tran,
        'D3b: case 7 posted': 'SYNTH00000000007' in tran,
        'D4-bal: ACCT-CURR-BAL acct 6': a(6, 12, 24),
        'D4-bal: TRAN-CAT-BAL 6/01/0001': unzoned(t(6, '01')[17:28]),
        'D4-cc: ACCT-CURR-CYC-CREDIT acct 7': a(7, 78, 90),
        'D4-cd: ACCT-CURR-CYC-DEBIT acct 8': a(8, 90, 102),
        'D4-cd: raw bytes of that field': acct['00000000008'][90:102],
        'O3: TRANSACT FILLER (331-350)': ', '.join(sorted({filler(l[330:350]) for l in tran.values()})),
    }
    rows.append(out)

for key in rows[0]:
    print(f'{key:38} | ' + ' | '.join(str(r[key]) for r in rows))
print(f'{"settings":38} | ' + ' | '.join(SETTINGS))
