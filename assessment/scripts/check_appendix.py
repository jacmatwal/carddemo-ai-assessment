"""Run every count command in a doc's appendix exactly as GitHub renders it, and compare the result.

For each appendix row `| Cn | command cell | result cell |`:
  1. Take the first code span in the command cell and undo the table escape:
     GitHub renders `\\|` inside a table cell as `|`, so the command is run with `|`.
  2. Run it with bash from the repo root (60 s timeout).
  3. Compare: every number written in the result cell must appear in the output.
     References such as C12, §3.1 or L715 are ignored.

Status per row:
  MATCH   every number in the result appears in the output
  REVIEW  a number is missing, or the result has no number to compare: a human must check it
  ERROR   the command failed or printed nothing
  SKIP    the command cell has no code span
MATCH means the numbers agree. It does not check the words around them.

This runs shell commands taken from the doc. Use it only on this repo's own docs.
Run from anywhere:  python3 -I assessment/scripts/check_appendix.py assessment/01-inventory.md [...]
Exit status: 0 if every row is MATCH, 1 otherwise.
"""
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CELL_SPLIT = re.compile(r'(?<!\\)\|')                      # an unescaped pipe ends a table cell
NUM = re.compile(r'(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?!\w)')
REFS = re.compile(r'\]\([^)]*\)|\bC\d+\b|§\d+(?:\.\d+)*|\bL\d+(?:-L\d+)?\b')


def numbers(text):
    out = set()
    for whole, frac in NUM.findall(REFS.sub(' ', text)):
        out.add(Decimal(whole.replace(',', '') + (frac or '')).normalize())
    return out


def check(doc):
    rows = []
    for line in Path(doc).read_text().splitlines():
        if not re.match(r'^\| C\d+ \|', line):
            continue
        cells = [c.strip() for c in CELL_SPLIT.split(line)[1:-1]]
        cid, cmd_cell, result = cells[0], cells[1], cells[-1]
        spans = re.findall(r'`([^`]+)`', cmd_cell)
        if not spans:
            rows.append((cid, 'SKIP', result, ''))
            continue
        cmd = spans[0].replace('\\|', '|')                       # what a reader copies from the page
        try:
            p = subprocess.run(['bash', '-c', cmd], cwd=ROOT, capture_output=True, text=True, timeout=60)
            out = ' '.join(p.stdout.split())
        except subprocess.TimeoutExpired:
            rows.append((cid, 'ERROR', result, 'timeout'))
            continue
        if not out:
            rows.append((cid, 'ERROR', result, ' '.join(p.stderr.split())[:120] or 'no output'))
            continue
        want, got = numbers(result), numbers(out)
        missing = want - got
        status = 'MATCH' if want and not missing else 'REVIEW'
        note = out if status == 'MATCH' else f"missing {sorted(map(str, missing))} | output: {out}" if want else f"no number in result | output: {out}"
        rows.append((cid, status, result, note))
    return rows


def main(docs):
    bad = 0
    for doc in docs:
        rows = check(doc)
        print(f"## {doc}")
        for cid, status, result, note in rows:
            print(f"{cid:4} {status:6} doc: {result[:70]}\n{'':12}got: {note[:150]}")
        counts = {s: sum(r[1] == s for r in rows) for s in ('MATCH', 'REVIEW', 'ERROR', 'SKIP')}
        print(f"   summary: {counts}\n")
        bad += len(rows) - counts['MATCH']
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
