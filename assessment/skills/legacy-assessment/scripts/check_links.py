"""Check the relative links in a doc: the file is there, the line range is inside it, the heading exists.

It reads inline links, [text](target). It does not read reference-style or HTML links, and it does
not open web links; it prints how many it skipped. It cannot tell whether the cited lines say what
the doc claims. A person or the auditor must check that.
Usage:  python3 -I check_links.py <doc.md> [...]
Exit status: 0 if every relative link is good, 1 otherwise.
"""
import re
import subprocess
import sys
from pathlib import Path

LINK = re.compile(r'\]\(\s*(<[^>\n]*>|[^)\s]+)[^)\n]*\)')
CODE = re.compile(r'```.*?```|`[^`\n]*`', re.S)


def headings(path):
    """Heading anchors, as GitHub makes them: lower case, no punctuation, -1 and -2 for repeats."""
    found, seen = set(), {}
    for line in re.sub(r'```.*?```', '', path.read_text(errors='replace'), flags=re.S).splitlines():
        heading = re.match(r'#{1,6}\s+(.*)', line)
        if heading:
            text = re.sub(r'\]\([^)]*\)', '', heading[1].strip().lower())
            slug = re.sub(r'[^\w\- ]', '', text).replace(' ', '-')
            found.add(f'{slug}-{seen[slug]}' if slug in seen else slug)
            seen[slug] = seen.get(slug, 0) + 1
    return found


def git(folder, *args):
    return subprocess.run(['git', *args], cwd=folder, capture_output=True, text=True)


def problem(doc, link):
    path, _, anchor = link.partition('#')
    target = (doc.parent / path if path else doc).resolve()
    if path.startswith('/'):
        return 'absolute path'
    if not target.exists():
        return 'no such file'
    root = git(doc.resolve().parent, 'rev-parse', '--show-toplevel')
    if root.returncode == 0:
        if Path(root.stdout.strip()) not in (target, *target.parents):
            return 'outside the repository'
        if git(root.stdout.strip(), 'check-ignore', '-q', str(target)).returncode == 0:
            return 'ignored by git, so it will not be published'
    if not anchor:
        return None
    if target.is_dir():
        return 'a folder has no lines or headings'
    lines = re.fullmatch(r'L(\d+)(?:-L(\d+))?', anchor)
    if lines:
        first, last = int(lines[1]), int(lines[2] or lines[1])
        count = len(target.read_text(errors='replace').splitlines())
        return None if 1 <= first <= last <= count else f'file has {count} lines'
    if target.suffix != '.md':
        return 'line links look like #L12 or #L12-L20'
    return None if anchor in headings(target) else 'no such heading'


def main(docs):
    if not docs:
        sys.exit('give at least one document')
    bad = 0
    for doc in map(Path, docs):
        links = [link.strip('<>') for link in LINK.findall(CODE.sub('', doc.read_text()))]
        web = [link for link in links if re.match(r'[a-z]+:', link)]
        problems = [(link, problem(doc, link)) for link in links if link not in web]
        broken = [(link, why) for link, why in problems if why]
        print(f'{doc}: {len(problems)} relative links, {len(broken)} bad; {len(web)} web links not checked')
        for link, why in broken:
            print(f'  {link}: {why}')
        bad += len(broken)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
