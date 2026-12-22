# CardDemo Modernization Assessment

**What this is:** An AI coding agent, directed and reviewed by me, did the first phase of a legacy modernization on AWS CardDemo, an open-source COBOL mainframe application. It inventoried the system, extracted the business rules of the daily transaction-posting program, checked the ones the sample data exercises by running the original COBOL, and scoped a first project.

**Result:** 34 business rules (C1); the original COBOL, unmodified and run under GnuCOBOL, matched the agent's trace on 24 of 24 sample-run checks ([03b §2](03b-oracle-comparison.md#2-cbtrn02c-oracle-vs-trace)); four defects also reported upstream; one [scoped first project](05-scope.md).

## What it found

**Returning a purchase can get your next one rejected (F1).** This is batch posting, after the sale, not the approval at the till. Its credit-limit check adds returns to spending instead of subtracting them ([CBTRN02C.cbl:403-407](../app/cbl/CBTRN02C.cbl#L403-L407), [547-552](../app/cbl/CBTRN02C.cbl#L547-L552)). In the sample, a 579.88 return makes account 7's next purchase, 955.11, fail ([proof](03b-oracle-comparison.md#3-f1-confirmed)). Probably unintended (medium confidence).

**One account per interest run misses its interest (F9).** The job writes the last account's interest as a transaction but never adds it to the balance, and never resets the cycle totals the credit-limit check uses ([CBACT04C.cbl:188-220](../app/cbl/CBACT04C.cbl#L188-L220), [350-354](../app/cbl/CBACT04C.cbl#L350-L354)). The original program updated 49 of 50 accounts ([proof](03b-oracle-comparison.md#4-f9-confirmed)).

Both were found independently here and are also reported upstream ([PR #32](https://github.com/aws-samples/aws-mainframe-modernization-carddemo/pull/32), [issue #64](https://github.com/aws-samples/aws-mainframe-modernization-carddemo/issues/64)), as are two smaller ones, F3 and F6, found by reading the code ([03 §4](03-business-rules.md#4-findings-for-the-modernization-decision)).

## Where the AI got it wrong

A second, read-only agent audited the first against the code: every business rule, and samples or full checks of the other documents. I spot-checked the results. The mistakes are [logged](04-agent-failure-log.md): 106 so far, 72 caught by the auditor, 25 by the agent's own checks, 9 through my review (C2). Three that mattered:

- **A wrong rule led to a real defect.** The agent said the interest job resets every account. Checking that found F9 (#20).
- **The test tool was wrong too.** It dropped trailing spaces, so one "fact" rested on bytes never captured (#36).
- **The stand-in compiler isn't the mainframe's.** IBM's [Enterprise COBOL for z/OS guide, p. 392](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=428) documents +0 for zero results; GnuCOBOL wrote −0 after an overflow. Which one the mainframe writes there is still unconfirmed (#66).

## What I decided

Some read errors in the posting program aren't trapped, so a transaction may post without its limit and expiry checks (F8, medium confidence). The agent recommended stopping the run. I changed that to retry once if the error is temporary, then stop, and tied it to the agent's all-or-nothing rule: a failed run saves nothing, so a rerun should be safe. I also added an option for the business to set the record aside and continue, stopping at the third such error ([05b §5](05b-build-spec-cbtrn02c.md#5-decisions-before-build)).

## Not done yet

The Python rebuild of the posting program, tests for the rules the sample never triggers, and any run on z/OS.

## Documents

| Read this | For |
|---|---|
| [05-scope.md](05-scope.md) | The first project: fit check, scope, decisions, size |
| [03-business-rules.md](03-business-rules.md) | 34 rules and nine findings, each tied to its code |
| [03b-oracle-comparison.md](03b-oracle-comparison.md) | The original COBOL's results against the agent's |
| [04-agent-failure-log.md](04-agent-failure-log.md), [human-review-log.md](human-review-log.md) | What went wrong, and what I checked |
| [01-inventory.md](01-inventory.md), [02-dependency-map.md](02-dependency-map.md) | Programs, files, jobs and how they connect |
| [05b-build-spec-cbtrn02c.md](05b-build-spec-cbtrn02c.md) | Build detail for the posting program |
| [oracle/](oracle/README.md), [scripts/](scripts/), [auditor.md](../.claude/agents/auditor.md) | How to rerun the proof, the checks and the audit |

<details>
<summary>Count commands</summary>

Run from the repo root. Inside table cells, `\|` stands for a plain `|`. 24 of 24 and 49 of 50 are [03b C51 and C62](03b-oracle-comparison.md#appendix--count-commands).

| ID | Command | Result |
|---|---|---|
| C1 | `grep -cE '^[\|] (V\|P\|E\|O\|D)[0-9]+ [\|]' assessment/03-business-rules.md` | 34 |
| C2 | `python3 -I assessment/scripts/failure_log_counts.py` ([script](scripts/failure_log_counts.py)) | agent mistakes: Self-check 25, Auditor agent 72, Human review 9, total 106; with audit objections to the reviewer's own wording, 111 |

</details>

Directed and reviewed by [Jacob Walker](https://www.linkedin.com/in/j-matt-walker)
