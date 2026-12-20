"""Static upper bound for the CBTRN02C overlimit test (rule V3) on the repo sample data.

Rule V3 (CBTRN02C.cbl:403-413): WS-TEMP-BAL = ACCT-CURR-CYC-CREDIT - ACCT-CURR-CYC-DEBIT + DALYTRAN-AMT.
Rule P5 (CBTRN02C.cbl:548-552): amounts >= 0 add to CYC-CREDIT, amounts < 0 add to CYC-DEBIT.
So, starting from the file's cycle values, WS-TEMP-BAL can never exceed
CYC-CREDIT - CYC-DEBIT + sum(|amount|) for that account, whatever the record order.
If that bound is <= ACCT-CREDIT-LIMIT, reason 102 cannot fire for the account.

This is not a simulation of CBTRN02C. It only says which accounts *could* hit rule V3.
Run from the repo root:  python3 -I assessment/scripts/overlimit_bound.py
"""
from decimal import Decimal  # fixed-point, like COBOL; avoids float rounding at bound == limit

POS = {'{': 0, **{c: i + 1 for i, c in enumerate('ABCDEFGHI')}}   # sign overpunch, positive
NEG = {'}': 0, **{c: i + 1 for i, c in enumerate('JKLMNOPQR')}}   # sign overpunch, negative


def zoned(field, decimals):
    """Decode a signed zoned-decimal field (trailing overpunch sign) from the ASCII sample files."""
    last = field[-1]
    if last in POS:
        digit, sign = POS[last], 1
    elif last in NEG:
        digit, sign = NEG[last], -1
    else:
        digit, sign = int(last), 1
    return sign * Decimal(field[:-1] + str(digit)).scaleb(-decimals)


D = 'app/data/ASCII/'


def main():
    xref = {l[0:16]: l[25:36] for l in open(D + 'cardxref.txt')}       # XREF-CARD-NUM -> XREF-ACCT-ID
    acct = {l[0:11]: l for l in open(D + 'acctdata.txt')}              # ACCT-ID -> record
    total = {}
    for l in open(D + 'dailytran.txt'):
        a = xref[l[262:278]]                                            # DALYTRAN-CARD-NUM (offset 262)
        total[a] = total.get(a, Decimal(0)) + abs(zoned(l[132:143], 2))  # DALYTRAN-AMT S9(09)V99

    exceed = []
    for a, t in sorted(total.items()):
        rec = acct[a]
        limit = zoned(rec[24:36], 2)                                    # ACCT-CREDIT-LIMIT S9(10)V99
        bound = zoned(rec[78:90], 2) - zoned(rec[90:102], 2) + t        # CYC-CREDIT - CYC-DEBIT + sum|amt|
        if bound > limit:
            exceed.append(a)
    print(f"accounts with transactions: {len(total)}; accounts whose bound exceeds the credit limit: {len(exceed)}")
    return exceed


if __name__ == '__main__':
    main()
