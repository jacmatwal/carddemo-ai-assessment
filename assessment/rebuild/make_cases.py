"""Write the input files for the test cases the sample data cannot cover (03-business-rules.md section 5.2).

One card and one account per case, so each result stands alone. Expected results are not
written here: they come from running the original COBOL (run_original.sh).
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
POSITIVE, NEGATIVE = '{ABCDEFGHI', '}JKLMNOPQR'
DAY = '2022-06-10'


def zoned(cents, digits):
    text = f'{abs(cents):0{digits}d}'
    return text[:-1] + (NEGATIVE if cents < 0 else POSITIVE)[int(text[-1])]


def account(n, limit=100_00, credit=0, debit=0, expiry='2099-12-31', balance=0):
    return (f'{n:011d}Y{zoned(balance, 12)}{zoned(limit, 12)}{zoned(0, 12)}2020-01-01{expiry}2020-01-01'
            f'{zoned(credit, 12)}{zoned(debit, 12)}').ljust(300)


def card(n, account_number=None):
    return f'{9000000000000000 + n}{n:09d}{account_number or n:011d}'.ljust(50)


def balance(n, cents=0, kind='01'):
    return f'{n:011d}{kind}0001{zoned(cents, 11)}'.ljust(50, '0')


def transaction(number, card_number, amount, text, day=DAY, kind='01', category=1):
    amount = amount if isinstance(amount, str) else zoned(amount, 11)
    return (f'CASE{number:012d}{kind}{category:04d}{"TEST":<10}{text:<100}{amount}{1:09d}{"MERCHANT":<50}{"CITY":<50}{"00000":<10}'
            f'{9000000000000000 + card_number}{day} 12:00:00.000000').ljust(350)


def write(name, **files):
    folder = HERE / 'cases' / name
    folder.mkdir(parents=True, exist_ok=True)
    for file, records in files.items():
        (folder / f'{file}.txt').write_text(''.join(f'{r}\n' for r in records))


# (rule, what the case shows, account settings, [amounts], transaction settings)
RULES = [
    ('V1', 'card not in the cross-reference', None, [10_00], {}),
    ('V2', 'account not in the account file', None, [10_00], {}),
    ('V3', 'exactly at the limit', {}, [100_00], {}),
    ('V3', 'one cent over the limit', {}, [100_01], {}),
    ('V3', 'a return is itself rejected', {'credit': 500_00}, [-50_00], {}),
    ('V4', 'purchase the day after expiry', {'expiry': '2022-06-09'}, [10_00], {}),
    ('V4', 'purchase on the expiry day', {'expiry': DAY}, [10_00], {}),
    ('V4', 'blank expiry date', {'expiry': ' ' * 10}, [10_00], {}),
    ('V5', 'over limit and expired', {'expiry': '2022-06-09'}, [100_01], {}),
    ('P3', 'two postings to a category created in this run', {}, [10_00, 5_25], {'kind': '02'}),
    ('P5', 'zero amount', {}, [0], {}),
    ('P5', 'negative zero amount', {}, ['0000000000}'], {}),
    ('P4', 'a return then a purchase, back to exactly zero', {}, [-50_00, 50_00], {}),
    ('F1', 'an earlier return makes this purchase fail', {'debit': -60_00}, [50_00], {}),
    ('D1', 'amount with no sign in its last digit', {}, ['00000001234'], {}),
]


def main():
    daily, cards, accounts, balances = [], [], [], []
    for n, (rule, text, settings, amounts, extra) in enumerate(RULES, 1):
        if rule != 'V1':
            cards.append(card(n, 99 if rule == 'V2' else None))
        if settings is not None:
            accounts.append(account(n, **settings))
            balances.append(balance(n))
        daily += [transaction(n * 100 + i, n, amount, f'{rule} {text}', **extra) for i, amount in enumerate(amounts, 1)]
    write('rules', dailytran=daily, cardxref=cards, acctdata=accounts, tcatbal=balances)

    # E4 and F4: the third record repeats the first record's ID, so the original stops there.
    masters = dict(cardxref=[card(n) for n in (1, 2, 3)], acctdata=[account(n) for n in (1, 2, 3)],
                   tcatbal=[balance(n) for n in (1, 2, 3)])
    good = [transaction(1, 1, 10_00, 'first'), transaction(2, 2, 20_00, 'second')]
    write('duplicate', dailytran=good + [transaction(1, 3, 30_00, 'same ID as the first')], **masters)
    write('corrected', dailytran=good + [transaction(3, 3, 30_00, 'corrected ID')], **masters)


if __name__ == '__main__':
    main()
