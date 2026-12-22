"""Tests for the rebuild. Run from the repo root: python3 -I assessment/rebuild/test_posting.py

Parity tests compare with outputs of the original COBOL, saved in ../oracle/out.
Decision tests cover behaviour that differs from the original on purpose (05b section 5).
"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare  # noqa: E402
import posting  # noqa: E402

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parents[1] / 'app/data/ASCII'
CASES, ORIGINAL = HERE / 'cases', compare.ORIGINAL
CARD_1, ACCOUNT_1 = '9000000000000001', '00000000001'


def daily_file(change):
    """The sample daily file, changed."""
    rows = (SAMPLE / 'dailytran.txt').read_text().splitlines(keepends=True)
    file = tempfile.NamedTemporaryFile('w', suffix='.txt')
    file.write(''.join(change(rows)))
    file.flush()
    return file


class Parity(unittest.TestCase):
    """Same input, same output as the original COBOL."""

    def same(self, source, original, daily=None, **options):
        job, code, stop = compare.rebuild(source, daily, **options)
        self.assertIsNone(stop)
        self.assertEqual(compare.differences(job, code, ORIGINAL / original), [])
        return job

    def test_sample(self):
        job = self.same(SAMPLE, 'cbtrn02c')
        self.assertEqual((job.processed, len(job.rejects)), (300, 38))

    def test_sample_through_the_command_line(self):
        with tempfile.TemporaryDirectory() as folder:
            code, printed = run_program(SAMPLE, Path(folder) / 'out')
        self.assertEqual((code, printed), (4, (ORIGINAL / 'cbtrn02c/sysout.txt').read_text()))

    def test_sample_without_the_return(self):
        with daily_file(lambda rows: rows[:153] + rows[154:]) as daily:
            self.same(SAMPLE, 'f1_no154', daily.name)

    def test_sample_up_to_the_return(self):
        with daily_file(lambda rows: rows[:154]) as daily:
            self.same(SAMPLE, 'f1_upto154', daily.name)

    def test_first_two_records(self):
        with daily_file(lambda rows: rows[:2]) as daily:
            self.same(SAMPLE, 'prefix2', daily.name)

    def test_rules_the_sample_never_triggers(self):
        job = self.same(CASES / 'rules', 'cases/rules')
        self.assertEqual({r[350:354] for r in job.rejects}, {'0100', '0101', '0102', '0103'})

    def test_f1_fix_equals_the_cobol_with_the_same_fix(self):
        self.same(SAMPLE, 'cases/f1-fix-sample', fix_f1=True)
        self.same(CASES / 'rules', 'cases/f1-fix-rules', fix_f1=True)

    def test_overflow(self):
        """Equal except one byte: the sign of a zero left by an overflow (D4)."""
        job, code, _ = compare.rebuild(HERE.parent / 'oracle/synthetic')
        found = compare.differences(job, code, ORIGINAL / 'compiler/std-ibm/synthetic')
        self.assertEqual(len(found), 1)
        rebuild, original = found[0].split('\n')[1:]
        self.assertEqual(rebuild.split(maxsplit=1)[1], original.split(maxsplit=1)[1].replace('00000000000}', '00000000000{'))

    def test_broken_rebuilds_are_caught(self):
        """Break one rule at a time; the comparison must notice."""
        breaks = {
            'V3 boundary': ('to_cents', lambda text, what='', real=posting.to_cents: real(text, what) - (what == 'LIMIT')),
            'P5 sign': ('ACCT_CYC_DEBIT', posting.ACCT_CYC_CREDIT),
            'P1 key': ('TRAN_TYPE', slice(18, 20)),
            'V4 date': ('TRAN_ORIG_DATE', slice(278, 279)),
            'P4 field': ('ACCT_BAL', posting.ACCT_LIMIT),
        }
        for name, (target, value) in breaks.items():
            with self.subTest(name), mock.patch.object(posting, target, value):
                job, code, stop = compare.rebuild(CASES / 'rules')
                self.assertTrue(stop or compare.differences(job, code, ORIGINAL / 'cases/rules'))


class FailingFile(posting.KeyedFile):
    """Returns a chosen error status for the first few reads."""

    def __init__(self, file, status, times):
        super().__init__(file.records.values(), file.key_length)
        self.status, self.times = status, times

    def read(self, key):
        if self.times:
            self.times -= 1
            return self.status, None
        return super().read(key)


def run_program(source, out):
    """Run posting.py as a user would. Returns (exit code, what it printed)."""
    screen = io.StringIO()
    with mock.patch('sys.argv', ['x', '--in', str(source), '--out', str(out)]), contextlib.redirect_stdout(screen):
        return posting.main(), screen.getvalue()


class Decisions(unittest.TestCase):
    """Where the rebuild differs from the original on purpose."""

    def post(self, *, xref_errors=0, account_errors=0, balance_errors=0, change=None, **options):
        daily, xref, accounts, balances = posting.load(CASES / 'corrected')
        if change:
            daily = [change(daily[0])] + daily[1:]
        job = posting.PostingRun(FailingFile(xref, '93', xref_errors), FailingFile(accounts, '93', account_errors),
                                 FailingFile(balances, '93', balance_errors), **options)
        return job, job.run(daily)

    def test_f4_a_failed_run_saves_nothing(self):
        """A duplicate transaction ID stops both versions. Only the original leaves balances changed."""
        with tempfile.TemporaryDirectory() as folder:
            for case, expected_code, saved in (('duplicate', 231, False), ('corrected', 0, True)):
                out = Path(folder) / case
                code, printed = run_program(CASES / case, out)
                self.assertEqual(code, expected_code)
                self.assertEqual(out.exists(), saved)
                if not saved:       # same messages as the original, up to the abend
                    original = (ORIGINAL / 'cases/duplicate/sysout.txt').read_text()
                    self.assertEqual(printed, original[:original.index('CEE3ABD')])
            rebuild = (out / 'acctdata.txt').read_text()
        self.assertEqual(rebuild, (ORIGINAL / 'cases/corrected/acctdata.txt').read_text())

        def charged(folder):
            return [posting.to_cents(r[posting.ACCT_BAL]) for r in compare.records(ORIGINAL / 'cases' / folder / 'acctdata.txt', 300)]
        self.assertEqual(charged('corrected'), [10_00, 20_00, 30_00])
        self.assertEqual(charged('rerun'), [20_00, 40_00, 60_00])       # the original, rerun: charged twice

    def test_f8_a_read_error_stops_the_run(self):
        for errors, key in (({'xref_errors': 1}, CARD_1), ({'account_errors': 1}, ACCOUNT_1)):
            with self.assertRaisesRegex(posting.Stop, f'KEY {key}\nFILE STATUS IS: NNNN9051'):
                self.post(**errors)

    def test_f8_a_temporary_error_is_retried_once(self):
        job, code = self.post(account_errors=1, transient=['93'])
        self.assertEqual((code, len(job.transactions.records)), (0, 3))
        with self.assertRaises(posting.Stop):
            self.post(account_errors=2, transient=['93'])

    def test_f8_quarantine_option_stops_at_the_third_error(self):
        job, code = self.post(account_errors=2, quarantine=True)
        self.assertEqual((code, [r[350:354] for r in job.rejects], len(job.transactions.records)), (4, ['0104', '0104'], 1))
        with self.assertRaises(posting.Stop):
            self.post(account_errors=3, quarantine=True)

    def test_quarantine_does_not_cover_errors_after_posting_starts(self):
        with self.assertRaisesRegex(posting.Stop, 'ERROR READING TRANSACTION BALANCE FILE'):
            self.post(balance_errors=1, quarantine=True)

    def test_a_field_that_is_not_a_number_stops_the_run_and_names_the_record(self):
        for field, name, text in ((posting.TRAN_AMT, 'AMOUNT', '00000A1000{'), (posting.TRAN_CAT, 'CATEGORY', '00X1'),
                                  (posting.TRAN_MERCHANT, 'MERCHANT ID', ' ' * 9)):
            with self.assertRaisesRegex(posting.Stop, f'DAILY RECORD 1, ID CASE000000000001: {name} IS NOT NUMERIC'):
                self.post(change=lambda r: posting.put(r, field, text))

    def test_a_record_of_the_wrong_length_stops_the_run(self):
        with self.assertRaisesRegex(posting.Stop, 'DAILY RECORD 1 IS 349 BYTES'):
            self.post(change=lambda r: r[:-1])

    def test_a_failed_account_update_stops_the_run(self):
        with mock.patch.object(FailingFile, 'rewrite', lambda self, record: '23' if self.key_length == 11 else '00'):
            with self.assertRaisesRegex(posting.Stop, 'ERROR REWRITING ACCOUNT FILE'):
                self.post()

    def test_a_master_balance_that_is_not_a_number_stops_the_run(self):
        daily, xref, accounts, balances = posting.load(CASES / 'corrected')
        accounts.records[ACCOUNT_1] = posting.put(accounts.records[ACCOUNT_1], posting.ACCT_LIMIT, ' ' * 12)
        with self.assertRaisesRegex(posting.Stop, 'DAILY RECORD 1, ID CASE000000000001: LIMIT IS NOT NUMERIC'):
            posting.PostingRun(xref, accounts, balances).run(daily)

    def test_a_master_record_that_is_too_long_stops_the_run(self):
        with self.assertRaisesRegex(posting.Stop, 'LONGER THAN 50 BYTES'):
            posting.read_lines(CASES / 'corrected/acctdata.txt', 'ACCOUNT MASTER FILE', 50)

    def test_a_duplicate_key_in_a_master_file_stops_the_run(self):
        with self.assertRaisesRegex(posting.Stop, 'DUPLICATE KEY'):
            posting.KeyedFile(['1' * 50, '1' * 50], 11)

    def test_odd_dates_are_listed_not_rejected(self):
        job, code = self.post(change=lambda r: posting.put(r, posting.TRAN_ORIG_DATE, '06/10/2022'))
        self.assertEqual((code, job.odd_dates), (0, ["CASE000000000001 ORIG-TS '06/10/2022'"]))

    def test_a_missing_file_stops_the_run(self):
        code, printed = run_program(CASES, 'not-created')
        self.assertEqual((code, printed.splitlines()),
                         (231, [posting.START, 'ERROR OPENING DALYTRAN', 'FILE STATUS IS: NNNN0035', 'ABENDING PROGRAM']))


if __name__ == '__main__':
    unittest.main()
