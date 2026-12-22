"""Compare one rebuild run with one run of the original COBOL, byte for byte.

Bytes left out, as agreed in 05b section 4: the clock timestamp (its format is checked)
and filler the original never sets.
"""
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import posting  # noqa: E402

ORIGINAL = Path(__file__).resolve().parents[1] / 'oracle/out'
STAMP = re.compile(r'\d{4}-\d\d-\d\d-\d\d\.\d\d\.\d\d\.\d\d0000')


def lines(path):
    return path.read_text(encoding='latin-1').split('\n')


def records(path, length):
    return [r.ljust(length) for r in lines(path) if r]


def rebuild(source, daily=None, **options):
    """Run the rebuild. Returns (job, return code, stop message or None)."""
    daily, *files = posting.load(source, daily)
    job = posting.PostingRun(*files, **options)
    try:
        return job, job.run(daily), None
    except posting.Stop as stop:
        return job, posting.ABEND % 256, str(stop)


def differences(job, code, original):
    """Returns a list of differences between a finished rebuild run and the original's output folder."""
    found = []

    def compare(name, ours, theirs):
        if len(ours) != len(theirs):
            found.append(f'{name}: {len(ours)} records, original has {len(theirs)}')
        found.extend(f'{name} record {n}:\n  rebuild  {a!r}\n  original {b!r}'
                     for n, (a, b) in enumerate(zip(ours, theirs), 1) if a != b)

    existing = {k for k in job.balances.records if f'TCATBAL record not found for key : {k}.. Creating.' not in job.sysout}

    def no_new_filler(rows):                    # filler of category records created in this run
        return [r if r[:17] in existing else r[:28] for r in rows]

    with tempfile.TemporaryDirectory() as folder:       # compare the files as saved
        saved = Path(folder) / 'out'
        posting.save(job, saved)
        ours = {f: records(saved / f'{f}.txt', 0) for f in ('dalyrejs', 'acctdata', 'tcatbal', 'transact')}
    transactions = records(original / 'transact.txt', 350)
    compare('return code', [str(code)], [(original / 'rc.txt').read_text().strip()])
    compare('SYSOUT', job.sysout, [r for r in lines(original / 'sysout.txt') if r])
    compare('DALYREJS', ours['dalyrejs'], records(original / 'dalyrejs.txt', 430))
    compare('ACCOUNT', ours['acctdata'], records(original / 'acctdata.txt', 300))
    compare('TCATBAL', no_new_filler(ours['tcatbal']), no_new_filler(records(original / 'tcatbal.txt', 50)))
    compare('TRANSACT', [r[:304] for r in ours['transact']], [r[:304] for r in transactions])
    found += [f'timestamp format: {r[304:330]!r}' for r in ours['transact'] + transactions if not STAMP.fullmatch(r[304:330])]
    return found
