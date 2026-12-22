"""Check a doc's count appendix. Kept as a short name for the skill's script, which does the work:
assessment/skills/legacy-assessment/scripts/check_counts.py

    python3 -I assessment/scripts/check_appendix.py assessment/01-inventory.md [...]
"""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parents[1] / 'skills/legacy-assessment/scripts/check_counts.py'), run_name='__main__')
