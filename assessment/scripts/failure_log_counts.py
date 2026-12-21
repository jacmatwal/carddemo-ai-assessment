"""Count the entries in 04-agent-failure-log.md by category and by who caught them.

Cells are split on unescaped pipes, as GitHub renders the table (`\\|` inside a cell is a literal pipe).
Fails if a row has the wrong number of cells, an unknown category or an unknown Caught-by value.
Run from anywhere:  python3 -I assessment/scripts/failure_log_counts.py
"""
import re
import sys
from collections import Counter
from pathlib import Path

LOG = Path(__file__).resolve().parents[1] / '04-agent-failure-log.md'
CELL_SPLIT = re.compile(r'(?<!\\)\|')
CATEGORIES = ['hallucinated name', 'unresolved copybook', 'misread PIC/data type', 'missed control-flow path',
              'wrong CICS semantics', 'wrong JCL/dataset mapping', 'overconfident inference',
              'broken citation link', 'count error', 'incomplete claim', 'internal inconsistency',
              'evidence-tooling defect', 'repo rule not followed', 'recommendation revised in review',
              'misread instruction', 'reviewer wording']
NOT_AGENT = 'reviewer wording'   # auditor FAILs on reviewer-written text: logged, not agent mistakes
CAUGHT_BY = ['Self-check', 'Auditor agent', 'Human review']


def main():
    counts = Counter()
    rows = 0
    for line in LOG.read_text().splitlines():
        if not re.match(r'^\| \d+ \|', line):
            continue
        cells = [c.strip() for c in CELL_SPLIT.split(line)[1:-1]]
        if len(cells) != 8:
            sys.exit(f'row {cells[0]}: {len(cells)} cells, expected 8')
        who, cat = cells[5], cells[6]
        cat = next((c for c in CATEGORIES if c.lower() == cat.lower()), None) or sys.exit(f'row {cells[0]}: category {cells[6]!r}')
        if who not in CAUGHT_BY:
            sys.exit(f'row {cells[0]}: Caught by {who!r}')
        counts[cat, who] += 1
        rows += 1
    print(f"{'category':34}" + ''.join(f'{w:>15}' for w in CAUGHT_BY) + f"{'total':>8}")
    for cat in CATEGORIES:
        print(f'{cat:34}' + ''.join(f'{counts[cat, w]:>15}' for w in CAUGHT_BY) + f'{sum(counts[cat, w] for w in CAUGHT_BY):>8}')
    agent = [c for c in CATEGORIES if c != NOT_AGENT]
    print(f"{'agent mistakes':34}" + ''.join(f'{sum(counts[c, w] for c in agent):>15}' for w in CAUGHT_BY) + f'{rows - sum(counts[NOT_AGENT, w] for w in CAUGHT_BY):>8}')
    print(f"{'total':34}" + ''.join(f'{sum(counts[c, w] for c in CATEGORIES):>15}' for w in CAUGHT_BY) + f'{rows:>8}')


if __name__ == '__main__':
    main()
