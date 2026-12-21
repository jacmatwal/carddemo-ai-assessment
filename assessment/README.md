# CardDemo Modernization Assessment: Case Study

**What this is:** An AI coding agent, directed and reviewed by me, did the first phase of a legacy modernization on AWS CardDemo, an open-source COBOL mainframe application: inventory the system, extract the business rules of its daily transaction-posting program, prove those rules by compiling and running the original COBOL, and scope a rebuild. Every claim about the code cites its source lines. The agent re-ran every count and spot-checked citations, an independent auditor agent checked every business rule and a sample of other claims, and I spot-checked citations and revised recommendations.

**Result:** 34 business rules; the original COBOL, compiled and run unmodified, matched the agent's trace on 24 of 24 sample-run checks; four defects also reported upstream.

## Headline findings

**F1. A return makes later purchases more likely to be declined.** The over-limit test is cycle credits − cycle debits + amount ([CBTRN02C.cbl:403-407](../app/cbl/CBTRN02C.cbl#L403-L407)). Returns accumulate as negative "debits" ([L547-L552](../app/cbl/CBTRN02C.cbl#L547-L552)), so subtracting them adds them. In the sample, a 579.88 return ([dailytran.txt:154](../app/data/ASCII/dailytran.txt#L154)) makes account 7's next purchase, 955.11, fail with reason 102 ([:155](../app/data/ASCII/dailytran.txt#L155)). Oracle confirmation: [03b §3](03b-oracle-comparison.md#3-f1-confirmed).
Also reported upstream in [PR #32](https://github.com/aws-samples/aws-mainframe-modernization-carddemo/pull/32); found independently here and confirmed with the oracle.
Likely impact (medium confidence): customers who return goods can be declined while their net spending is under the limit.

**F9. Interest calculation never updates the last account.** CBACT04C updates an account only when the next account number appears ([CBACT04C.cbl:194-196](../app/cbl/CBACT04C.cbl#L194-L196)); the branch for the last one ([L219-L220](../app/cbl/CBACT04C.cbl#L219-L220)) never runs, because the loop ([L188](../app/cbl/CBACT04C.cbl#L188)) ends first. The oracle updated 49 of 50 accounts ([03b C62](03b-oracle-comparison.md#appendix--count-commands)). Oracle confirmation: [03b §4](03b-oracle-comparison.md#4-f9-confirmed).
Also reported upstream in [issue #64](https://github.com/aws-samples/aws-mainframe-modernization-carddemo/issues/64); found independently here and confirmed with the oracle.
Likely impact (high confidence): each run, one account's interest is written as a transaction but never added to its balance, and its cycle totals, which feed the over-limit test, are not reset ([L353-L354](../app/cbl/CBACT04C.cbl#L353-L354)).

**External check** (by Jacob Walker, logged in [human-review-log.md](human-review-log.md); neither report was consulted during the assessment): upstream [PR #32](https://github.com/aws-samples/aws-mainframe-modernization-carddemo/pull/32) lists three CBTRN02C defects, and this assessment found all three independently: F1, F3 (reason code 109 set but never acted on, [CBTRN02C.cbl:556](../app/cbl/CBTRN02C.cbl#L556)) and F6 (wrong status variable in an error message, [CBTRN02C.cbl:649](../app/cbl/CBTRN02C.cbl#L649)). F3 and F6 come from the code only: they sit on fault-only paths that the oracle runs on sample data cannot test. F9 matches [issue #64](https://github.com/aws-samples/aws-mainframe-modernization-carddemo/issues/64). Details: [03 §4](03-business-rules.md#4-findings-for-the-modernization-decision).

## Method

- **Inventory**: programs, files, jobs and dependencies, every count backed by a command: [01](01-inventory.md), [02](02-dependency-map.md).
- **Business rules**: CBTRN02C, one cited rule per row with a test case: [03](03-business-rules.md).
- **Independent oracle**: original COBOL compiled unmodified with GnuCOBOL, run on the sample data; 24 of 24 checks match the agent's trace; not z/OS: [03b](03b-oracle-comparison.md).
- **Scope**: Python rebuild of CBTRN02C, accepted on byte-identical outputs except the clock timestamp and FILLER bytes: [05](05-scope.md).

## How the AI's work was checked

1. **Self-check**: the agent re-opens 5 random citations and re-runs every count command ([check_appendix.py](scripts/check_appendix.py)).
2. **Auditor agent**: a read-only subagent ([auditor.md](../.claude/agents/auditor.md)) that accepts only the code as evidence; it checks every rule in 03 and 10 random claims elsewhere.
3. **Human review**: Jacob Walker spot-checks citations, checks findings against upstream reports, and changes recommendations.

Every mistake goes into [04-agent-failure-log.md](04-agent-failure-log.md). Counts by category and by who caught it (C2):

| Category | Self-check | Auditor agent | Human review | Total |
|---|---|---|---|---|
| Hallucinated name | 0 | 0 | 0 | 0 |
| Unresolved copybook | 1 | 0 | 0 | 1 |
| Misread PIC/data type | 1 | 1 | 0 | 2 |
| Missed control-flow path | 3 | 6 | 0 | 9 |
| Wrong CICS semantics | 0 | 0 | 0 | 0 |
| Wrong JCL/dataset mapping | 0 | 5 | 0 | 5 |
| Overconfident inference | 2 | 11 | 3 | 16 |
| Broken citation link | 3 | 5 | 0 | 8 |
| Count error | 12 | 6 | 0 | 18 |
| Incomplete claim | 0 | 15 | 1 | 16 |
| Internal inconsistency | 0 | 6 | 0 | 6 |
| Evidence-tooling defect | 1 | 2 | 0 | 3 |
| Repo rule not followed | 1 | 1 | 3 | 5 |
| Recommendation revised in review | 0 | 0 | 1 | 1 |
| Misread instruction | 0 | 0 | 1 | 1 |
| **Agent mistakes** | **24** | **58** | **9** | **91** |
| Reviewer wording (auditor FAILs on text the reviewer wrote; not agent mistakes) | 0 | 5 | 0 | 5 |
| **Total** | **24** | **63** | **9** | **96** |

Of the 91 agent mistakes, the auditor, which runs after the self-check, caught 58. The three most instructive:

- [#20](04-agent-failure-log.md), Auditor: a rule said the interest job resets the cycle totals the over-limit test uses; checking it found F9.
- [#36](04-agent-failure-log.md), Auditor: the oracle's dump tool dropped trailing spaces, so a "fact" about FILLER rested on bytes never captured. The checking tool needed checking.
- [#66](04-agent-failure-log.md), Human review: all synthetic expected results came from the oracle, but the [IBM Enterprise COBOL for z/OS 6.4 Programming Guide, p. 392](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=428) documents +0 for a zero result where GnuCOBOL writes −0. The oracle is not the production compiler.

## Human decisions

Logged in [human-review-log.md](human-review-log.md). F8: an I/O error other than "not found" on the cross-reference or account read is not trapped ([CBTRN02C.cbl:383-391](../app/cbl/CBTRN02C.cbl#L383-L391), [L395-L421](../app/cbl/CBTRN02C.cbl#L395-L421)); likely (medium confidence), the record may post without the over-limit and expiry checks. The agent recommended stopping the run. Jacob Walker changed it to: retry once on a transient status, otherwise abend (code 999, [L707-L711](../app/cbl/CBTRN02C.cbl#L707-L711)) and log the key and status, paired with F4, all or nothing per run, so a rerun is safe (high confidence). Business-owner option: quarantine the record with a new reject code, behind a circuit breaker ([05 §5](05-scope.md#5-decisions-before-build)).

## Next

Next: Python parity rebuild of CBTRN02C against the acceptance criteria in [05 §4](05-scope.md#4-acceptance-criteria).

## Repo map

- [01-inventory.md](01-inventory.md): programs, files, jobs, counts
- [02-dependency-map.md](02-dependency-map.md): screen, job and file dependencies
- [03-business-rules.md](03-business-rules.md): CBTRN02C rules, findings F1–F9
- [03b-oracle-comparison.md](03b-oracle-comparison.md): GnuCOBOL oracle vs the agent's trace
- [04-agent-failure-log.md](04-agent-failure-log.md): every agent mistake, plus auditor FAILs on reviewer wording
- [05-scope.md](05-scope.md): first-project scope
- [human-review-log.md](human-review-log.md): human checks and decisions
- [oracle/](oracle/README.md): oracle scripts, shims, outputs
- [scripts/](scripts/): trace and count scripts, appendix checker
- [auditor.md](../.claude/agents/auditor.md): auditor subagent definition

<details>
<summary>Count commands</summary>

Run from the repo root. Inside table cells, `\|` stands for a plain `|`. C1 counts the 34 rules; C2 counts the failure-log table. 24 of 24: [03b C51](03b-oracle-comparison.md#appendix--count-commands); 49 of 50: [03b C62](03b-oracle-comparison.md#appendix--count-commands).

| ID | Command | Result |
|---|---|---|
| C1 | `grep -cE '^[\|] (V\|P\|E\|O\|D)[0-9]+ [\|]' assessment/03-business-rules.md` | 34 |
| C2 | `python3 -I assessment/scripts/failure_log_counts.py` ([script](scripts/failure_log_counts.py)) | agent mistakes: Self-check 24, Auditor agent 58, Human review 9, total 91; with reviewer wording, 96 |

</details>

Directed and reviewed by [Jacob Walker](https://www.linkedin.com/in/j-matt-walker)
