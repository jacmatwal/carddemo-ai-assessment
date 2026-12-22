"""Build synthetic CBTRN02C inputs for the compiler-difference check (03b section 6).

Writes dailytran.txt, cardxref.txt, acctdata.txt and tcatbal.txt next to this
script. Layouts come from the copybooks: CVTRA06Y (daily, 350 bytes), CVACT03Y
(xref, 50), CVACT01Y (account, 300), CVTRA01Y (TCATBAL, 50). Amounts are zoned
decimal with the sign overpunched in the last byte, as in app/data/ASCII.

Cases (one account each, daily records run in this order):
  1 P2-init  first TCATBAL access of the run is a create -> FILLER = initial
             WORKING-STORAGE content
  2 P2-read  update a TCATBAL record whose FILLER is a marker ...
  3 P2-left  ... then create a new key: FILLER should carry the marker
  4 SET      reject with WS-TEMP-BAL = 800,000,001.00 (sets a known old value)
  5 D3a      true WS-TEMP-BAL 1,000,000,110.00 > limit 900,000,000.00
  6 SET      as 4
  7 D3b      true WS-TEMP-BAL 1,000,000,110.00 > limit 600,000,000.00
  8 D4-bal   ACCT-CURR-BAL 9,999,999,999.00 + 999,999,999.99 and
             TRAN-CAT-BAL 999,999,999.00 + 999,999,999.99 overflow
  9 D4-cc    ACCT-CURR-CYC-CREDIT 9,999,999,999.00 + 1.00 overflows
 10 D4-cd    ACCT-CURR-CYC-DEBIT -9,999,999,999.00 - 1.00 overflows
How cases 5 and 7 tell the behaviours apart: high-order truncation leaves
110.00 -> both post; keeping the old value (800,000,001.00) -> 5 posts, 7 is
rejected; the exact value or a stop on size error -> both rejected or abend.
"""
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
POS, NEG = '{ABCDEFGHI', '}JKLMNOPQR'
MARK = 'SYNTHETIC-FILLER-MARK1'          # 22 bytes, TCATBAL FILLER marker


def zoned(value, digits):
    """S9(digits-2)V99 as text, sign overpunched in the last byte."""
    cents = int(Decimal(value) * 100)
    s = str(abs(cents)).rjust(digits, '0')
    assert len(s) == digits, (value, digits)
    return s[:-1] + (NEG if cents < 0 else POS)[int(s[-1])]


def unzoned(text):
    last = text[-1]
    sign, d = (-1, NEG.index(last)) if last in NEG else (1, POS.index(last))
    return sign * Decimal(text[:-1] + str(d)) / 100


def acct(n, bal, limit, cc, cd):
    r = (f'{n:011d}' + 'Y' + zoned(bal, 12) + zoned(limit, 12) + zoned(0, 12)
         + '2020-01-01' + '2099-12-31' + '2020-01-01' + zoned(cc, 12) + zoned(cd, 12)
         + ' ' * 10 + ' ' * 10 + ' ' * 178)
    assert len(r) == 300
    return r


def xref(n):
    r = f'90000000000000{n:02d}' + f'{n:09d}' + f'{n:011d}' + ' ' * 14
    assert len(r) == 50
    return r


def tcat(n, typ, bal, filler='0' * 22):
    r = f'{n:011d}' + typ + '0001' + zoned(bal, 11) + filler
    assert len(r) == 50
    return r


def daily(seq, n, typ, amt, case):
    r = (f'SYNTH{seq:011d}' + typ + '0001' + 'SYNTHETIC '.ljust(10) + case.ljust(100)
         + zoned(amt, 11) + '0' * 9 + 'SYNTHETIC MERCHANT'.ljust(50) + 'NOWHERE'.ljust(50)
         + '00000'.ljust(10) + f'90000000000000{n:02d}' + '2022-06-10 12:00:00.000000'
         + ' ' * 26 + ' ' * 20)
    assert len(r) == 350
    # same offsets as assessment/scripts/trace_sample.py (amount, card, orig ts)
    assert unzoned(r[132:143]) == Decimal(amt) and r[262:278] == f'90000000000000{n:02d}'
    assert r[278:288] == '2022-06-10'
    return r


ACCTS = [acct(1, 0, 1000, 0, 0),                                  # P2-init
         acct(2, 0, 1000, 0, 0),                                  # P2-read / P2-left
         acct(3, 0, 100, 800000000, 0),                           # SET
         acct(4, 0, 900000000, 1000000100, 0),                    # D3a
         acct(5, 0, 600000000, 1000000100, 0),                    # D3b
         acct(6, '9999999999.00', '9999999999.99', 0, 0),         # D4-bal
         acct(7, 0, 100, '9999999999.00', '9999999999.00'),       # D4-cc
         acct(8, 0, 100, '-9999999999.00', '-9999999999.00')]     # D4-cd
TCATS = [tcat(2, '01', 100, MARK),
         tcat(6, '01', '999999999.00')]
DAILY = [daily(1, 1, '01', '10.00', 'P2-init: first TCATBAL access is a create'),
         daily(2, 2, '01', '5.00', 'P2-read: read a TCATBAL record with a FILLER marker'),
         daily(3, 2, '02', '5.00', 'P2-left: create after a read'),
         daily(4, 3, '01', '1.00', 'SET: reject, WS-TEMP-BAL 800000001.00'),
         daily(5, 4, '01', '10.00', 'D3a: WS-TEMP-BAL 1000000110.00 vs limit 900000000.00'),
         daily(6, 3, '01', '1.00', 'SET: reject, WS-TEMP-BAL 800000001.00'),
         daily(7, 5, '01', '10.00', 'D3b: WS-TEMP-BAL 1000000110.00 vs limit 600000000.00'),
         daily(8, 6, '01', '999999999.99', 'D4-bal: ACCT-CURR-BAL and TRAN-CAT-BAL overflow'),
         daily(9, 7, '01', '1.00', 'D4-cc: ACCT-CURR-CYC-CREDIT overflow'),
         daily(10, 8, '01', '-1.00', 'D4-cd: ACCT-CURR-CYC-DEBIT overflow')]

for name, rows in [('acctdata.txt', ACCTS), ('cardxref.txt', [xref(n) for n in range(1, 9)]),
                   ('tcatbal.txt', TCATS), ('dailytran.txt', DAILY)]:
    (HERE / name).write_text(''.join(r + '\n' for r in rows))
print('wrote', len(ACCTS), 'accounts,', len(TCATS), 'TCATBAL records,', len(DAILY), 'daily records')
