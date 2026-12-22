# 05 – Scope: First Project, Card Posting to Statement

Written as if CardDemo were a customer's production system. Detail for the first slice: [05b](05b-build-spec-cbtrn02c.md).

**The project:** rebuild the six batch jobs that post card transactions, charge interest, report, and produce statements. Prove each one against the original, then run both side by side through one month-end.

**Why this one:** it moves customers' money. Running two of its programs already confirmed three behaviours that affect customers' accounts (F1, F4 and F9 below).

## 1. Fit check

| Check | Status | We stop if |
|---|---|---|
| Bounded | 6 jobs, 5 COBOL programs, 3,186 lines (C1), no CICS in them (C2) | The boundary can't be agreed |
| Source | In the repo, Apache 2.0 ([LICENSE:2-4](../LICENSE#L2-L4)) | The customer can't show it owns the source or may change it |
| Original can be run | CBTRN02C and CBACT04C: yes ([03b](03b-oracle-comparison.md)). The other three: not tried | There is no test run and no captured output to compare with |
| Access | UNKNOWN: compiler options, one month-end's input and output files, runbook. The report's date-range input (DATEPARM) has no sample in the repo | It isn't granted by the start date |
| Decision-maker | UNKNOWN | Nobody is named to make the section 4 decisions |

## 2. In scope

| Slice | Jobs | Programs | Lines (C1) |
|---|---|---|---|
| 1. Posting | [POSTTRAN](../app/jcl/POSTTRAN.jcl#L23) | CBTRN02C | 731 |
| 2. Interest and merge | [INTCALC](../app/jcl/INTCALC.jcl#L22), [TRANBKP](../app/jcl/TRANBKP.jcl#L23-L62), [COMBTRAN](../app/jcl/COMBTRAN.jcl#L22-L48) | CBACT04C | 652 |
| 3. Report | [TRANREPT](../app/jcl/TRANREPT.jcl#L23-L80) | CBTRN03C | 649 |
| 4. Statements | [CREASTMT](../app/jcl/CREASTMT.JCL#L22-L96) | CBSTM03A, CBSTM03B | 1,154 |

A Python version of slice 1 gives the same output as the original under GnuCOBOL, apart from [listed exceptions](rebuild/README.md); it has not been checked against z/OS or connected to real files.

The line counts cover COBOL only. TRANBKP and COMBTRAN are sort and copy jobs with no COBOL, and TRANREPT and CREASTMT also sort or filter before their program runs ([TRANREPT.jcl:37-48](../app/jcl/TRANREPT.jcl#L37-L48), [CREASTMT.JCL:44-54](../app/jcl/CREASTMT.JCL#L44-L54)); that logic is in scope.

**Out:** online screens, including the one that requests the report ([CORPT00C.cbl:94](../app/cbl/CORPT00C.cbl#L94)); PDF conversion (TXT2PDF1); the jobs that load reference data and starting balances; the jobs that close and reopen online files around batch; data migration; and cutover. Online programs also update the account and transaction files ([02 §3](02-dependency-map.md#3-program-to-file-matrix)), so the rebuilt jobs run on copies until a later project moves those programs.

## 3. Done means

1. Every output file matches the original byte for byte, except exclusions agreed in writing (clock timestamps, filler bytes the program never sets). Both versions run with the same fixed clock, because the report picks transactions by that timestamp ([TRANREPT.jcl:42-48](../app/jcl/TRANREPT.jcl#L42-L48)).
2. Test records cover each rule the production sample never triggers.
3. One full month-end runs in parallel, with every difference explained.

## 4. Decisions the customer makes before build

| Decision | Our default |
|---|---|
| **F1.** A return counts against the credit limit. In the sample, fixing it cuts rejections from 38 to 23: 17 more purchases post, and 2 that used to post are rejected ([rebuild](rebuild/README.md#what-fixing-f1-would-change)). Fix it? | Match the original first; fix as a separate, tested release |
| **F9.** The last account in each interest run never gets its interest added, and its cycle totals, which feed the credit-limit check, are not reset ([03b §4](03b-oracle-comparison.md#4-f9-confirmed)). Fix it? | Same |
| **Report total.** At end of file the report adds the last transaction's amount again, so the final page and grand totals are too high or low by that amount ([CBTRN03C.cbl:200-203](../app/cbl/CBTRN03C.cbl#L200-L203), after [:287](../app/cbl/CBTRN03C.cbl#L287)). Inference (High): read from the code, not run. Fix it? | Same |
| **Statement limits.** The statement program has room for 51 cards and 10 transactions per card ([CBSTM03A.CBL:225-230](../app/cbl/CBSTM03A.CBL#L225-L230)) and never checks for more ([L818-L829](../app/cbl/CBSTM03A.CBL#L818-L829)). What should happen above that? | Match the original within the limits; remove them in the rebuild |
| **F4.** A failure partway through posting can charge customers twice on rerun. Confirmed with three test accounts under GnuCOBOL, starting the rerun with an empty transaction file ([rebuild](rebuild/README.md#where-it-differs-on-purpose)). | All or nothing per run |
| **F8.** Some read errors are not trapped, so a transaction may post unchecked (Inference (Med), [03 §4](03-business-rules.md#4-findings-for-the-modernization-decision)). | Retry once if the error is temporary, then stop |

Nine smaller decisions for slice 1: [05b §5](05b-build-spec-cbtrn02c.md#5-decisions-before-build).

## 5. Size

Inference (Low), to be re-estimated after slice 1: **about 13 weeks**, one engineer plus agents.

| Part | Weeks | Basis |
|---|---|---|
| Access, and rules for the other four programs | 3 | Assumption. Only CBTRN02C has a rules catalog today; the other four are 2,455 lines (C1) |
| Build and prove | 5 | Slice 1's estimate, 5–6 days for 731 lines ([05b §6](05b-build-spec-cbtrn02c.md#6-risks-size-expansion)), scaled to 3,186 lines. Sort and copy steps are not in that estimate |
| Parallel run | 5 | Must include a month-end: Control-M runs INTCALC monthly ([CardDemo.controlm:69](../app/scheduler/CardDemo.controlm#L69)) |

## 6. Risks

- **Statements are the hardest slice.** CBSTM03A rewrites its own jumps ([CBSTM03A.CBL:300-310](../app/cbl/CBSTM03A.CBL#L300-L310)) and reads z/OS control blocks ([L266-L291](../app/cbl/CBSTM03A.CBL#L266-L291)). Inference (High): it won't run unmodified off the mainframe. Its expected output has to come from z/OS, or from a copy with the control-block section removed; that section only displays job details. Neither has been tried.
- **Job order is UNKNOWN.** The two scheduler files cover different jobs and neither orders all six; the report job runs on request from an online screen ([02 §2.2](02-dependency-map.md#22-scheduled-chains)).
- **Our proof so far uses GnuCOBOL, not z/OS** ([03b §7](03b-oracle-comparison.md#7-limits-of-this-oracle)).

## 7. Next projects

| Project | Lines (C3) | Why next |
|---|---|---|
| Transaction entry and bill payment (COTRN02C, COBIL00C) | 1,355 | They write the transaction file ([COTRN02C.cbl:713](../app/cbl/COTRN02C.cbl#L713), [COBIL00C.cbl:512](../app/cbl/COBIL00C.cbl#L512)); bill payment also updates accounts ([COBIL00C.cbl:379](../app/cbl/COBIL00C.cbl#L379)) |
| Account update (COACTUPC) | 4,236 | Last online program that updates accounts ([COACTUPC.cbl:4066](../app/cbl/COACTUPC.cbl#L4066)). Screens that only read these files still need a plan before cutover |

## 8. Open questions

| # | Question | Who answers |
|---|---|---|
| 1 | Who owns the source and may change it? | Customer legal |
| 2 | Which compiler options does production use? | Mainframe team |
| 3 | Can we have one month-end's input and output files, and the runbook? | Operations |
| 4 | Who makes the section 4 decisions? | Executive sponsor |
| 5 | In what order do the six jobs run? | Operations |

<details>
<summary>Count commands</summary>

Run from the repo root. Inside table cells, `\|` stands for a plain `|`.

| ID | Command | Result |
|---|---|---|
| C1 | `cd app/cbl; wc -l CBTRN02C.cbl CBACT04C.cbl CBTRN03C.cbl CBSTM03A.CBL CBSTM03B.CBL; cat CBSTM03A.CBL CBSTM03B.CBL \| wc -l; cat CBACT04C.cbl CBTRN03C.cbl CBSTM03A.CBL CBSTM03B.CBL \| wc -l` | 731, 652, 649, 924, 230; total 3,186; CBSTM03A plus CBSTM03B 1,154; all but CBTRN02C 2,455 |
| C2 | `cd app/cbl; cat CBTRN02C.cbl CBACT04C.cbl CBTRN03C.cbl CBSTM03A.CBL CBSTM03B.CBL \| grep -c 'EXEC CICS'` | 0 |
| C3 | `cd app/cbl; cat COTRN02C.cbl COBIL00C.cbl \| wc -l; wc -l < COACTUPC.cbl` | 1,355; 4,236 |

</details>
