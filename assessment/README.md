# CardDemo Modernization Assessment: Case Study

An AI agent assessed AWS CardDemo, a 31-program COBOL/CICS/VSAM mainframe application ([01 C5](01-inventory.md#appendix--count-commands)), by extracting 34 cited business rules from its daily posting program (C1) and checking them against the original COBOL compiled unmodified: it matched the agent's trace on 24 of 24 checks ([03b C51](03b-oracle-comparison.md#appendix--count-commands)) and confirmed two defects, F1 and F9.

## Headline findings

**F1. A return makes later purchases more likely to be declined.** The over-limit test is cycle credits − cycle debits + amount ([CBTRN02C.cbl:403-407](../app/cbl/CBTRN02C.cbl#L403-L407)). Returns accumulate as negative "debits" ([L547-L552](../app/cbl/CBTRN02C.cbl#L547-L552)), so subtracting them adds them. In the sample, a 579.88 return ([dailytran.txt:154](../app/data/ASCII/dailytran.txt#L154)) makes account 7's next purchase, 955.11, fail with reason 102 ([:155](../app/data/ASCII/dailytran.txt#L155)); without the return it posts, and a later account 7 purchase fails instead. Oracle confirmation: [03b §3](03b-oracle-comparison.md#3-f1-confirmed).
Business impact, Inference (Med): customers who return goods can be declined while their net spending is under the limit.

**F9. Interest calculation never updates the last account.** CBACT04C updates an account only when the next account number appears ([CBACT04C.cbl:194-196](../app/cbl/CBACT04C.cbl#L194-L196)); the branch for the last one ([L219-L220](../app/cbl/CBACT04C.cbl#L219-L220)) never runs, because the loop ([L188](../app/cbl/CBACT04C.cbl#L188)) ends first. The oracle updated 49 of 50 accounts ([03b C62](03b-oracle-comparison.md#appendix--count-commands)). Oracle confirmation: [03b §4](03b-oracle-comparison.md#4-f9-confirmed).
Business impact, Inference (High): each run, one account's interest is written as a transaction but never added to its balance, and its cycle totals, which feed the over-limit test, are not reset ([L353-L354](../app/cbl/CBACT04C.cbl#L353-L354)).

## Method

- **Inventory**: programs, files, jobs and dependencies, every count backed by a command: [01](01-inventory.md), [02](02-dependency-map.md).
- **Business rules**: CBTRN02C, one cited rule per row with a test case: [03](03-business-rules.md).
- **Independent oracle**: original COBOL compiled unmodified with GnuCOBOL, run on the sample data; 24 of 24 checks match the agent's trace; not z/OS: [03b](03b-oracle-comparison.md).
- **Scope**: Python rebuild of CBTRN02C, accepted on byte-identical outputs except the clock timestamp and FILLER bytes: [05](05-scope.md).

## How the AI's work was checked

1. **Self-check**: the agent re-opens 5 random citations and re-runs every count command ([check_appendix.py](scripts/check_appendix.py)).
2. **Auditor agent**: a read-only subagent ([auditor.md](../.claude/agents/auditor.md)) that accepts only the code as evidence; it checks every rule in 03 and 10 random claims elsewhere.
3. **Human review**: a reviewer spot-checks citations and changes recommendations.

Every mistake goes into [04-agent-failure-log.md](04-agent-failure-log.md). Counts by category and by who caught it (C2):

| Category | Self-check | Auditor agent | Human review | Total |
|---|---|---|---|---|
| Hallucinated name | 0 | 0 | 0 | 0 |
| Unresolved copybook | 1 | 0 | 0 | 1 |
| Misread PIC/data type | 1 | 1 | 0 | 2 |
| Missed control-flow path | 3 | 6 | 0 | 9 |
| Wrong CICS semantics | 0 | 0 | 0 | 0 |
| Wrong JCL/dataset mapping | 0 | 5 | 0 | 5 |
| Overconfident inference | 2 | 10 | 3 | 15 |
| Broken citation link | 3 | 5 | 0 | 8 |
| Count error | 11 | 6 | 0 | 17 |
| Other | 3 | 22 | 4 | 29 |
| **Total** | **24** | **55** | **7** | **86** |

The auditor, which runs after the self-check, caught 55 of 86. The three most instructive:

- [#20](04-agent-failure-log.md), Auditor: a rule said the interest job resets the cycle totals the over-limit test uses; checking it found F9.
- [#36](04-agent-failure-log.md), Auditor: the oracle's dump tool dropped trailing spaces, so a "fact" about FILLER rested on bytes never captured. The checking tool needed checking.
- [#66](04-agent-failure-log.md), Human review: all synthetic expected results came from the oracle, but the z/OS compiler guide documents +0 for a zero result where GnuCOBOL writes −0. The oracle is not the production compiler.

## Human decisions

Logged in [human-review-log.md](human-review-log.md). F8: an I/O error other than "not found" on the cross-reference or account read is not trapped ([CBTRN02C.cbl:383-391](../app/cbl/CBTRN02C.cbl#L383-L391), [L395-L421](../app/cbl/CBTRN02C.cbl#L395-L421)); Inference (Med): the record may post without the over-limit and expiry checks. The agent recommended stopping the run. The reviewer changed it to: retry once on a transient status, otherwise abend (code 999, [L707-L711](../app/cbl/CBTRN02C.cbl#L707-L711)) and log the key and status, paired with F4, all or nothing per run, so a rerun is safe (Inference (High)). Business-owner option: quarantine the record with a new reject code, behind a circuit breaker ([05 §5](05-scope.md#5-decisions-before-build)).

## Next

Python parity rebuild of CBTRN02C, in progress; nothing committed yet. Acceptance criteria: [05 §4](05-scope.md#4-acceptance-criteria).

## Repo map

- [01-inventory.md](01-inventory.md): programs, files, jobs, counts
- [02-dependency-map.md](02-dependency-map.md): screen, job and file dependencies
- [03-business-rules.md](03-business-rules.md): CBTRN02C rules, findings F1–F9
- [03b-oracle-comparison.md](03b-oracle-comparison.md): GnuCOBOL oracle vs the agent's trace
- [04-agent-failure-log.md](04-agent-failure-log.md): every agent mistake
- [05-scope.md](05-scope.md): first-project scope
- [human-review-log.md](human-review-log.md): human checks and decisions
- [oracle/](oracle/README.md): oracle scripts, shims, outputs
- [scripts/](scripts/): trace and count scripts, appendix checker
- [auditor.md](../.claude/agents/auditor.md): auditor subagent definition

## Appendix – Count commands

Run from the repo root. Inside table cells, `\|` stands for a plain `|`. Other numbers link to the appendix row that counts them.

| ID | Command | Result |
|---|---|---|
| C1 | `grep -cE '^[\|] (V\|P\|E\|O\|D)[0-9]+ [\|]' assessment/03-business-rules.md` | 34 |
| C2 | `python3 -I assessment/scripts/failure_log_counts.py` ([script](scripts/failure_log_counts.py)) | totals: Self-check 24, Auditor agent 55, Human review 7, all 86 |
