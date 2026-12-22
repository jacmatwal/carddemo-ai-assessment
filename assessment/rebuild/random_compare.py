"""Run the original COBOL and the rebuild on the same random data and compare every output.

Needs GnuCOBOL (see ../oracle/README.md). Each seed gives the same data every time.
The data is built to hit the rules: missing cards and accounts, amounts near the limit, dates near
expiry, returns, zeros, new categories, two cards on one account, transaction IDs out of order, and
balances large enough to overflow. Every field holds valid data.
    python3 random_compare.py [runs] [records per run]
"""
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare  # noqa: E402
import make_cases as make  # noqa: E402

ORACLE = compare.ORIGINAL.parent
BIG = 10 ** 11                                  # a billion, in cents: overflows WS-TEMP-BAL (D3)


def build(folder, seed, count):
    rnd = random.Random(seed)
    accounts, cards, limits = [], [], {}
    for n in range(1, 41):
        cards.append(make.card(n, 900 + n if n > 37 else None))                  # 38-40: no such account
        if n > 37:
            continue
        big = n > 32
        limits[n] = rnd.randrange(BIG // 2, BIG) if big else rnd.randrange(500_00, 5000_00)
        accounts.append(make.account(
            n, limit=limits[n], expiry=rnd.choice(['2022-06-09', '2022-06-10', '2022-06-11', '2099-12-31', '2099-12-31']),
            credit=rnd.choice([0, 10 * BIG - rnd.randrange(1, BIG) if big else rnd.randrange(300_00)]),
            debit=rnd.choice([0, -rnd.randrange(300_00)]), balance=rnd.randrange(-900_00, 900_00)))
    cards += [make.card(n + 40, n) for n in range(1, 6)]                          # a second card on 1-5
    ids = rnd.sample(range(1, 10 ** 6), count)
    daily = []
    for number in ids:
        n = rnd.randrange(1, 48)                                                  # 46-47: no such card
        limit = limits.get(n - 40 if n > 40 else n, 500_00)
        amount = rnd.choice([rnd.randrange(1, 200_00), rnd.randrange(1, 200_00), -rnd.randrange(1, 200_00), 0,
                             limit + rnd.randrange(-2, 3), min(BIG - 1, limit * 2)])
        daily.append(make.transaction(number, n, amount, f'random {seed}', day=f'2022-06-{rnd.randrange(9, 13):02d}',
                                      kind=f'{rnd.randrange(1, 8):02d}', category=rnd.randrange(1, 4)))
    folder.mkdir(parents=True)
    for name, rows in dict(dailytran=daily, cardxref=cards, acctdata=accounts,
                           tcatbal=[make.balance(n, rnd.randrange(900_00)) for n in limits]).items():
        (folder / f'{name}.txt').write_text(''.join(f'{r}\n' for r in rows))


def main():
    runs, count = (int(x) for x in (sys.argv[1:] + ['25', '1000'][len(sys.argv) - 1:]))
    failed, tested, reasons = 0, 0, {}
    overflows, plain_fit = [], compare.posting.fit

    def counting_fit(cents, digits):
        if abs(cents) >= 10 ** digits:
            overflows.append(cents)
        return plain_fit(cents, digits)
    compare.posting.fit = counting_fit
    fixed_source = ORACLE / 'work/CBTRN02C-f1-fix.cbl'                            # made by run_original.sh
    for seed in range(1, runs + 1):
        for fix in (False, True):
            name, source = f'random/{seed}{"-fix" if fix else ""}', ORACLE / 'work/random-input'
            shutil.rmtree(source, ignore_errors=True)
            build(source, seed, count)
            env = dict(os.environ, ORACLE_DATA=str(source), BUILD_NAME='f1-fix' if fix else 'std-ibm')
            if fix:
                env['ORACLE_SRC'] = str(fixed_source)
            subprocess.run([ORACLE / 'run_cbtrn02c.sh', source / 'dailytran.txt', name], env=env, check=True, capture_output=True)
            job, code, stop = compare.rebuild(source, fix_f1=fix)
            assert stop is None, stop
            found = compare.differences(job, code, ORACLE / 'out' / name)
            failed += bool(found)
            tested += job.processed
            for r in job.rejects:
                reasons[r[350:354]] = reasons.get(r[350:354], 0) + 1
            for d in found[:3]:
                print(f'seed {seed}, F1 fix {fix}: {d}')
    shutil.rmtree(ORACLE / 'out/random')
    posted = tested - sum(reasons.values())
    print(f'runs compared: {runs * 2} ({runs} as coded, {runs} with the F1 fix)')
    print(f'transactions: {tested}; posted {posted}; rejected {dict(sorted(reasons.items()))}')
    print(f'results too large for their field (D3, D4): {len(overflows)}')
    print(f'runs with a difference: {failed}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
