"""Show finding F1 on the sample data: the credit-limit check as coded, then fixed.

    python3 assessment/rebuild/demo.py
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import posting  # noqa: E402

SAMPLE = Path(__file__).resolve().parents[2] / 'app/data/ASCII'
ACCOUNT = '00000000007'


def dollars(cents):
    return f'{cents / 100:,.2f}'


def run(fix):
    daily, *files = posting.load(SAMPLE)
    limit = posting.to_cents(files[1].records[ACCOUNT][posting.ACCT_LIMIT])
    job = posting.PostingRun(*files, fix_f1=fix)
    story = []
    validate = job.validate

    def watch(record):
        reason, account = validate(record)
        if account and account[:11] == ACCOUNT:
            amount = posting.to_cents(record[posting.TRAN_AMT])
            story.append((job.processed, amount, job.exposure(account, amount), reason))
        return reason, account
    job.validate = watch
    job.run(daily)
    return job, limit, story


def main():
    results = []
    for fix, title in ((False, 'AS CODED: spending - returns, but returns are stored as negatives, so they add'),
                       (True, 'FIXED: returns reduce spending')):
        job, limit, story = run(fix)
        results.append(job)
        print(f'\n{title}\nAccount 7, credit limit {dollars(limit)}')
        print(f'{"line":>6}{"amount":>12}{"checked":>12}   result')
        for line, amount, checked, reason in story:
            print(f'{line:>6}{dollars(amount):>12}{dollars(checked):>12}   {"REJECTED, over limit" if reason else "posted"}')
    coded, fixed = ({r[:16] for r in job.rejects} for job in results)
    print(f'\nWhole file, {results[0].processed} transactions: {len(coded)} rejected as coded, {len(fixed)} with the fix')
    print(f'Rejected only as coded: {len(coded - fixed)}. Rejected only with the fix: {len(fixed - coded)}')


if __name__ == '__main__':
    main()
