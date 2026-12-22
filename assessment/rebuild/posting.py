"""Daily transaction posting: a Python rebuild of CBTRN02C (job POSTTRAN).

Rule IDs (V1, P5, ...) refer to ../03-business-rules.md. Decisions (F1, F4, F8)
refer to section 5 of ../05b-build-spec-cbtrn02c.md. Money is held as whole
cents (int), so there is no rounding (D2).

    python3 posting.py --in <folder> --out <new folder> [--fix-f1]
"""
import argparse
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

# Byte positions, from the copybooks in app/cpy.
TRAN_ID, TRAN_TYPE, TRAN_CAT = slice(0, 16), slice(16, 18), slice(18, 22)       # CVTRA06Y, CVTRA05Y
TRAN_AMT, TRAN_MERCHANT, TRAN_CARD = slice(132, 143), slice(143, 152), slice(262, 278)
TRAN_ORIG_DATE, TRAN_BEFORE_PROC_TS = slice(278, 288), slice(0, 304)
XREF_ACCT = slice(25, 36)                                                       # CVACT03Y
ACCT_BAL, ACCT_LIMIT, ACCT_EXPIRY = slice(12, 24), slice(24, 36), slice(58, 68)  # CVACT01Y
ACCT_CYC_CREDIT, ACCT_CYC_DEBIT = slice(78, 90), slice(90, 102)
TCAT_BAL = slice(17, 28)                                                        # CVTRA01Y

REASONS = {100: 'INVALID CARD NUMBER FOUND', 101: 'ACCOUNT RECORD NOT FOUND', 102: 'OVERLIMIT TRANSACTION',
           103: 'TRANSACTION RECEIVED AFTER ACCT EXPIRATION',
           104: 'CARD OR ACCOUNT FILE READ ERROR'}      # 104 is new and proposed (F8 option)
MAX_QUARANTINED = 3                                     # F8 option: the run stops at the 3rd
ABEND = 999
START = 'START OF EXECUTION OF PROGRAM CBTRN02C'
POSITIVE, NEGATIVE = '{ABCDEFGHI', '}JKLMNOPQR'         # D1: sign and last digit share one byte


class Stop(Exception):
    """The run cannot continue. Nothing is saved (F4)."""


# --- Numbers -----------------------------------------------------------------

def must_be_digits(digits, what, text):
    if not re.fullmatch('[0-9]+', digits):
        raise ValueError(f'{what} IS NOT NUMERIC: {text!r}')            # run() adds which record


def to_cents(text, what='NUMBER'):
    """Zoned decimal text to cents: '0000005047G' is 504.77 (D1)."""
    head, last = text[:-1], text[-1]
    digit = NEGATIVE.find(last) if last in NEGATIVE else POSITIVE.find(last) if last in POSITIVE else last
    must_be_digits(f'{head}{digit}', what, text)
    return int(f'{head}{digit}') * (-1 if last in NEGATIVE else 1)


def fit(cents, digits):
    """Drop high-order digits that do not fit the field, as COBOL does (D3, D4)."""
    return (abs(cents) % 10 ** digits) * (-1 if cents < 0 else 1)


def to_zoned(cents, digits):
    cents = fit(cents, digits)                          # a result of zero is written as +0 (05b, D4)
    text = f'{abs(cents):0{digits}d}'
    return text[:-1] + (NEGATIVE if cents < 0 else POSITIVE)[int(text[-1])]


def signed(text):
    """Give an unsigned number its + sign, as the original's numeric MOVE does (P6)."""
    return text[:-1] + POSITIVE[int(text[-1])] if text[-1].isdigit() else text


def put(record, field, text):
    return record[:field.start] + text + record[field.stop:]


def add_to(record, field, cents):
    total = to_cents(record[field], 'BALANCE') + cents
    return put(record, field, to_zoned(total, field.stop - field.start))


# --- Files -------------------------------------------------------------------

def status_line(status):
    """O4. A status starting with 9 shows its second byte as a number, as the original does."""
    return f'FILE STATUS IS: NNNN{f"9{ord(status[1]):03d}" if status[0] == "9" else "00" + status}'


class KeyedFile:
    """Stands in for a VSAM keyed file. Every call returns a COBOL file status."""

    def __init__(self, records=(), key_length=16):
        self.key_length = key_length
        self.records = {}
        for record in records:
            if self.write(record) != '00':
                raise Stop(f'DUPLICATE KEY IN INPUT FILE: {record[:key_length]}')

    def read(self, key):
        return ('00', self.records[key]) if key in self.records else ('23', None)

    def write(self, record):
        if record[:self.key_length] in self.records:
            return '22'
        self.records[record[:self.key_length]] = record
        return '00'

    def rewrite(self, record):
        if record[:self.key_length] not in self.records:
            return '23'
        self.records[record[:self.key_length]] = record
        return '00'

    def in_key_order(self):
        return [self.records[k] for k in sorted(self.records)]


# --- The job -----------------------------------------------------------------

class PostingRun:
    def __init__(self, xref, accounts, balances, *, fix_f1=False, quarantine=False, transient=(), clock=datetime.now):
        self.xref, self.accounts, self.balances = xref, accounts, balances
        self.transactions = KeyedFile()                 # starts empty (O2)
        self.fix_f1, self.quarantine, self.transient, self.clock = fix_f1, quarantine, set(transient), clock
        self.rejects, self.sysout, self.odd_dates = [], [START], []
        self.processed = self.quarantined = 0

    def run(self, daily):
        """Post every daily record in file order (V7). Returns the return code."""
        for record in daily:
            self.processed += 1
            if len(record) != 350:
                raise Stop(f'DAILY RECORD {self.processed} IS {len(record)} BYTES, NOT 350')
            try:
                reason, account = self.validate(record)
                if reason:
                    self.rejects.append(f'{record}{reason:04d}{REASONS[reason]:<76}')        # V6, O1
                else:
                    self.post(record, account)
            except ValueError as error:
                raise Stop(f'DAILY RECORD {self.processed}, ID {record[TRAN_ID]}: {error}') from None
        self.sysout += [f'TRANSACTIONS PROCESSED :{self.processed:09d}',                     # E9
                        f'TRANSACTIONS REJECTED  :{len(self.rejects):09d}',
                        'END OF EXECUTION OF PROGRAM CBTRN02C']
        return 4 if self.rejects else 0                                                      # E7

    def validate(self, record):
        """Returns (reject reason or 0, account record)."""
        status, card = self.read_with_retry(self.xref, record[TRAN_CARD])
        if status == '23':
            return 100, None                                                                 # V1
        if status != '00':
            return self.read_failed('CROSS REF', record[TRAN_CARD], status)
        status, account = self.read_with_retry(self.accounts, card[XREF_ACCT])
        if status == '23':
            return 101, None                                                                 # V2
        if status != '00':
            return self.read_failed('ACCOUNT', card[XREF_ACCT], status)

        self.note_odd_dates(record, account)
        reason = 0
        if self.exposure(account, to_cents(record[TRAN_AMT], 'AMOUNT')) > to_cents(account[ACCT_LIMIT], 'LIMIT'):
            reason = 102                                                                     # V3
        if account[ACCT_EXPIRY] < record[TRAN_ORIG_DATE]:
            reason = 103                                                                     # V4; replaces 102 (V5)
        return reason, account

    def exposure(self, account, amount):
        """The figure compared with the credit limit. F1 is the sign of `debit`."""
        credit = to_cents(account[ACCT_CYC_CREDIT], 'CYCLE CREDIT')
        debit = to_cents(account[ACCT_CYC_DEBIT], 'CYCLE DEBIT')    # returns: zero or negative (P5)
        if self.fix_f1:
            return fit(credit + debit + amount, 11)                 # returns reduce spending
        return fit(credit - debit + amount, 11)                     # as coded: returns add to spending

    def post(self, record, account):
        """P7: category balance, then account, then transaction."""
        amount = to_cents(record[TRAN_AMT], 'AMOUNT')
        for field, name in ((TRAN_CAT, 'CATEGORY'), (TRAN_MERCHANT, 'MERCHANT ID')):
            must_be_digits(record[field], name, record[field])

        key = account[:11] + record[TRAN_TYPE] + record[TRAN_CAT]                            # P1
        status, balance = self.balances.read(key)
        if status == '23':                                                                   # P2
            self.sysout.append(f'TCATBAL record not found for key : {key}.. Creating.')
            new = f'{key}{to_zoned(amount, 11)}'.ljust(50)
            self.check(self.balances.write(new), 'ERROR WRITING TRANSACTION BALANCE FILE')
        else:                                                                                # P3
            self.check(status, 'ERROR READING TRANSACTION BALANCE FILE')
            self.check(self.balances.rewrite(add_to(balance, TCAT_BAL, amount)),
                       'ERROR REWRITING TRANSACTION BALANCE FILE')

        account = add_to(account, ACCT_BAL, amount)                                          # P4
        account = add_to(account, ACCT_CYC_CREDIT if amount >= 0 else ACCT_CYC_DEBIT, amount)  # P5
        self.check(self.accounts.rewrite(account), 'ERROR REWRITING ACCOUNT FILE')

        now = self.clock()
        stamp = f'{now:%Y-%m-%d-%H.%M.%S}.{now.microsecond // 10000:02d}0000'                # P6
        posted = put(record, TRAN_AMT, signed(record[TRAN_AMT]))[TRAN_BEFORE_PROC_TS]
        self.check(self.transactions.write((posted + stamp).ljust(350)),
                   'ERROR WRITING TO TRANSACTION FILE')                                      # E4

    # Errors ------------------------------------------------------------------

    def check(self, status, message):
        if status != '00':
            raise Stop(f'{message}\n{status_line(status)}')

    def read_with_retry(self, file, key):
        status, record = file.read(key)
        if status in self.transient:                                                         # F8: retry once
            status, record = file.read(key)
        return status, record

    def read_failed(self, name, key, status):
        """F8: stop, or (business owner's option) set the record aside, up to a limit."""
        self.quarantined += 1
        if not self.quarantine or self.quarantined >= MAX_QUARANTINED:
            raise Stop(f'ERROR READING {name} FILE, KEY {key}\n{status_line(status)}')
        return 104, None

    def note_odd_dates(self, record, account):
        """V4 compares dates as text, which is only right for YYYY-MM-DD (D5)."""
        for name, text in (('ORIG-TS', record[TRAN_ORIG_DATE]), ('EXPIRY', account[ACCT_EXPIRY])):
            if not re.fullmatch(r'\d{4}-\d\d-\d\d', text):
                self.odd_dates.append(f'{record[TRAN_ID]} {name} {text!r}')


# --- Reading and saving ------------------------------------------------------

def read_lines(path, name, length=0):
    try:
        with open(path, encoding='latin-1', newline='\n') as f:
            records = [line.rstrip('\r\n').ljust(length) for line in f]
    except OSError as error:                                                                # E1
        status = '35' if isinstance(error, FileNotFoundError) else '30'
        raise Stop(f'ERROR OPENING {name}\n{status_line(status)}') from None
    if length and any(len(r) > length for r in records):
        raise Stop(f'{name} HAS A RECORD LONGER THAN {length} BYTES')
    return records


def load(folder, daily=None):
    """Returns (daily records, card cross-reference, accounts, category balances)."""
    folder = Path(folder)
    return (read_lines(daily or folder / 'dailytran.txt', 'DALYTRAN'),
            KeyedFile(read_lines(folder / 'cardxref.txt', 'CROSS REF FILE', 50), 16),
            KeyedFile(read_lines(folder / 'acctdata.txt', 'ACCOUNT MASTER FILE', 300), 11),
            KeyedFile(read_lines(folder / 'tcatbal.txt', 'TRANSACTION BALANCE FILE', 50), 17))


def save(job, folder):
    """F4, all or nothing: write a temporary folder, then rename it in one step."""
    folder, temporary = Path(folder), Path(f'{folder}.partial')
    shutil.rmtree(temporary, ignore_errors=True)
    temporary.mkdir(parents=True)
    for name, records in (('transact', job.transactions.in_key_order()), ('dalyrejs', job.rejects),
                          ('acctdata', job.accounts.in_key_order()), ('tcatbal', job.balances.in_key_order()),
                          ('cardxref', job.xref.in_key_order()), ('odd_dates', job.odd_dates)):
        with open(temporary / f'{name}.txt', 'w', encoding='latin-1', newline='\n') as f:
            f.writelines(f'{r}\n' for r in records)
    temporary.rename(folder)


def main():
    parser = argparse.ArgumentParser(description='Post one day of card transactions.')
    parser.add_argument('--in', dest='source', required=True, help='folder with dailytran, cardxref, acctdata, tcatbal (.txt)')
    parser.add_argument('--out', required=True, help='new folder for the results; must not exist')
    parser.add_argument('--fix-f1', action='store_true', help='net returns against spending in the credit-limit check')
    options = parser.parse_args()
    if Path(options.out).exists():
        sys.exit(f'{options.out} already exists')
    job = None
    try:
        daily, *files = load(options.source)
        job = PostingRun(*files, fix_f1=options.fix_f1)
        code = job.run(daily)
        save(job, options.out)
    except Stop as error:
        print('\n'.join((job.sysout if job else [START]) + [str(error), 'ABENDING PROGRAM']))
        return ABEND % 256                              # an exit status holds 0-255
    print('\n'.join(job.sysout))
    return code


if __name__ == '__main__':
    sys.exit(main())
