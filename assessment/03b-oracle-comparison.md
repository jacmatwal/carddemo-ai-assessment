# 03b – Oracle Comparison: CBTRN02C and CBACT04C Run Under GnuCOBOL (Day 3)

Open Question 8 in [03-business-rules.md](03-business-rules.md) said the expected results there come from the agent's own trace, so they are not independent evidence. This doc compiles the unmodified programs, runs them on the sample data, and compares the output with the trace. How to run it, and every shim: [oracle/README.md](oracle/README.md).

| Question | Answer | Where |
|---|---|---|
| Does the trace (03 C20) match CBTRN02C on the sample data? | Yes. 24 of 24 checks match; 0 mismatches (C51). There were 23 checks at first; the 24th (record lengths) was added after the audit. | §2 |
| Was anything in 03 wrong? | No rule, count or expected result in 03 is contradicted. Labels change (§5, §6.5, §6.6). | §5, §6.6 |
| F1 (dailytran.txt line 155) | Confirmed by three oracle runs. | §3 |
| F9 (CBACT04C skips the last account) | Confirmed: 49 of 50 accounts updated; account 50 is not. | §4 |
| Does the match depend on GnuCOBOL-specific behaviour? | Not for the bytes compared. No value in the run can come near its field's capacity. `-std=ibm`, `-std=mvs` and `-std=default` give byte-identical outputs, apart from the hundredths of a second in `TRAN-PROC-TS`, which come from the real clock. Only bytes taken from uninitialized WORKING-STORAGE change with compiler settings, and those bytes are excluded from the comparison. | §6 |
| Rules whose result changes between compiler settings | 2: P2 (FILLER of a TCATBAL record created before the first successful TCATBAL read) and O3 (TRANSACT FILLER). Marked compiler-dependent in 03. After reading the IBM manuals, 03 also marks D4 (sign of a zero result) and the §3.6 non-numeric amount compiler-dependent. | §6.5, §6.6 |
| New facts the trace could not give | 4 (TCATBAL FILLER, TRANSACT FILLER, blank `ACCT-GROUP-ID` in the sample, negative zero after overflow). | §5 |

## 1. Method

| Item | Detail | Source |
|---|---|---|
| Compiler | GnuCOBOL 3.1.2.0, Ubuntu 24.04.5 package `gnucobol3` 3.1.2-5.1ubuntu1; indexed file handler BDB (Berkeley DB) | [compiler.txt](oracle/out/cbtrn02c/compiler.txt) (C69) |
| Programs | [CBTRN02C.cbl](../app/cbl/CBTRN02C.cbl) and [CBACT04C.cbl](../app/cbl/CBACT04C.cbl) compiled in place with copybooks from `app/cpy`. No file under `app/` is changed (C55). | [run_cbtrn02c.sh](oracle/run_cbtrn02c.sh), [run_cbact04c.sh](oracle/run_cbact04c.sh) |
| Compile options | `-std=ibm -fsign=EBCDIC`. The sign option makes `{`/`A`–`R` overpunch decode as on the mainframe. Other settings: §6.3. | [oracle/README.md](oracle/README.md) |
| Compiler messages | None with default warnings (C56). With `-Wall`, one (C79): "precision of result may change with arithmetic-osvs" at the V3 `COMPUTE` ([CBTRN02C.cbl:403](../app/cbl/CBTRN02C.cbl#L403)). A run with `-fno-arithmetic-osvs` gives identical outputs (C57). | – |
| Shims | `CEE3ABD` stub, found at run time through `COB_LIBRARY_PATH` (the STEPLIB equivalent, [run_cbtrn02c.sh:47](oracle/run_cbtrn02c.sh#L47)); `DD_<name>` environment variables in place of JCL DDs; loader for the indexed files. CBACT04C also needs a PARM driver, which was not on the allowed list. It is needed because CBACT04C reads the JCL `PARM` through `PROCEDURE DIVISION USING` ([CBACT04C.cbl:180](../app/cbl/CBACT04C.cbl#L180), [INTCALC.jcl:22](../app/jcl/INTCALC.jcl#L22)). | [oracle/README.md](oracle/README.md) |
| Inputs | Sample files from `app/data/ASCII`, every record's content unchanged. Three changes while loading: CRs removed from `tcatbal.txt`; newlines removed from the fixed-length DALYTRAN; `cardxref.txt` lines are 36 bytes and are padded with spaces to the 50-byte record (C70). | run scripts, step 2 |
| Starting state | TRANSACT does not exist before a run. The run script deletes the work folder ([run_cbtrn02c.sh:24](oracle/run_cbtrn02c.sh#L24)), and CBTRN02C creates the file with `OPEN OUTPUT` ([CBTRN02C.cbl:256](../app/cbl/CBTRN02C.cbl#L256)). So O2 and 03 Open Question 3 (a TRANSACT that already holds records) are not exercised. | – |
| Capture | [DUMPIDX](oracle/tools/DUMPIDX.cbl) writes each indexed record as one text line at its full length (ACCOUNT 300, TCATBAL 50, TRANSACT 350 bytes) because the run sets `COB_LS_FIXED=TRUE` ([run_cbtrn02c.sh:57](oracle/run_cbtrn02c.sh#L57)). Without it GnuCOBOL drops trailing spaces, as the first version of this run did (failure log). `fold` splits DALYREJS into 430-byte lines. | – |
| Abend path | Not reached in any run in this doc: no `ABENDING PROGRAM` and no shim message (C58). The rebuild's duplicate-ID case, run later, reaches it ([rebuild](rebuild/README.md)). | – |
| Comparison | [compare_cbtrn02c.py](oracle/compare_cbtrn02c.py) loads [trace_sample.py](scripts/trace_sample.py) unchanged with `runpy` and checks each item. Negative test: changing one reject reason in a copy of the output gives 22 MATCH, 2 MISMATCH (C59). | – |

## 2. CBTRN02C: oracle vs trace

Oracle run: `run_cbtrn02c.sh` on the full sample. Expected column: the trace (03 C20) or, where marked, the rule in 03.

| # | Check | Oracle | Expected | Result |
|---|---|---|---|---|
| 1 | Records processed (SYSOUT) | 300 | 300 | MATCH |
| 2 | Records rejected (SYSOUT) | 38 | 38 | MATCH |
| 3 | Reject records written (DALYREJS) | 38 | 38 | MATCH |
| 4 | Records posted (TRANSACT records) | 262 | 262 | MATCH |
| 5 | Return code | 4 | 4 (E7) | MATCH |
| 6 | Rejected lines and reasons, in order | 38 lines, all 102 | same list | MATCH |
| 7 | Every captured record has its full length | 430 / 350 / 300 / 50 bytes | same | MATCH |
| 8 | Reject record bytes 1–350 = the daily record | 38 of 38 | 38 (O1) | MATCH |
| 9 | Reject trailer, all 80 bytes compared | `0102` + `OVERLIMIT TRANSACTION` padded with spaces to 76 | same (O1) | MATCH |
| 10 | Accounts with a reject | 17 | 17 | MATCH |
| 11 | Posted TRAN-IDs | same set | same set | MATCH |
| 12 | TRANSACT bytes 1–304 = daily record bytes 1–304 | 262 of 262 | 262 (P6) | MATCH |
| 13 | `TRAN-PROC-TS` is a 26-byte DB2-style timestamp | yes | yes (P6) | MATCH |
| 14 | `ACCT-CURR-BAL` per account | 50 of 50 equal | – | MATCH |
| 15 | `ACCT-CURR-CYC-CREDIT` per account | 50 of 50 equal | – | MATCH |
| 16 | `ACCT-CURR-CYC-DEBIT` per account | 50 of 50 equal | – | MATCH |
| 17 | ACCOUNT bytes changed outside those three fields | none | none (P4, P5) | MATCH |
| 18 | TCATBAL keys | same set | same set | MATCH |
| 19 | TCATBAL record count | 100 | 100 | MATCH |
| 20 | `TRAN-CAT-BAL` per key | 100 of 100 equal | – | MATCH |
| 21 | TCATBAL records from the file: bytes other than the balance unchanged | 50 of 50 | 50 (P3) | MATCH |
| 22 | SYSOUT "TCATBAL record not found" keys, in order | same list | same list (O4) | MATCH |
| 23 | Number of create messages / first key | 50 / `00000000020030001` | 50 / `00000000020030001` (O4) | MATCH |
| 24 | dailytran.txt line 155 reason (F1) | 102 | 102 | MATCH |

Count: C51. Oracle-side numbers: C52, C53.

Values after the first two records, from a prefix run ([dailytran.txt:1-2](../app/data/ASCII/dailytran.txt#L1-L2) only, C54). These are the worked examples in 03 rules P2–P5:

| 03 claim | Oracle |
|---|---|
| P4: account 7 balance 193.00 + 504.77 = 697.77 | 697.77 |
| P5: +504.77 → cycle credit; −919.00 → cycle debit | account 7 credit 504.77; account 20 debit −919.00 |
| P3: key `00000000007` `01` `0001`: 0.00 + 504.77 | 504.77 |
| P2: key `00000000020` `03` `0001` created with −919.00 | −919.00 |

## 3. F1: confirmed

F1 claims that the −579.88 credit on [dailytran.txt:154](../app/data/ASCII/dailytran.txt#L154) is what makes the 955.11 purchase on [dailytran.txt:155](../app/data/ASCII/dailytran.txt#L155) fail V3 ([CBTRN02C.cbl:403-407](../app/cbl/CBTRN02C.cbl#L403-L407)).

| Oracle run | Input | Result |
|---|---|---|
| `f1_upto154` | lines 1–154 | Account 7 before line 155: limit 2,065.00; cycle credit 933.10; cycle debit −579.88 (C60) |
| `cbtrn02c` | all 300 lines | Line 155 rejected with 102 (C61) |
| `f1_no154` | all lines except 154 | Line 155 posted (C61). Line 243, also account 7 ([dailytran.txt:243](../app/data/ASCII/dailytran.txt#L243)), is rejected with 102 instead, so the total stays 38 (C68). |

With the oracle's own account state: 933.10 − (−579.88) + 955.11 = 2,468.09 > 2,065.00, so 102. Without the credit: 933.10 − 0 + 955.11 = 1,888.21 ≤ 2,065.00, and the oracle posts it. F1's mechanism is confirmed by the program, not only by the trace. Without the credit, account 7 reaches its limit at a later record: the reject moves from line 155 to line 243.

Not testable by the oracle: F1's "net formula" figures (1,308.33 for line 155; 20 of 38 rejects would pass). They describe a formula the program does not contain. They stay trace arithmetic. A copy of the program with that formula was run later: line 155 posts, and the whole sample gives 23 rejects ([rebuild](rebuild/README.md#what-fixing-f1-would-change)).

## 4. F9: confirmed

Oracle run: `run_cbact04c.sh`. Its inputs are the ACCOUNT and TCATBAL files from the CBTRN02C oracle run (POSTTRAN before INTCALC), plus the sample CARDXREF and DISCGRP. PARM `2022071800` ([INTCALC.jcl:22](../app/jcl/INTCALC.jcl#L22)). RC 0.

| Item | Oracle |
|---|---|
| TCATBAL records read / accounts | 100 / 50; last account in key order: 50 (C62) |
| Interest transactions written to SYSTRAN | 50. Per-account totals equal an independent recomputation of TCATBAL balance × rate / 1200, truncated ([CBACT04C.cbl:464-465](../app/cbl/CBACT04C.cbl#L464-L465)) (C62) |
| Accounts where `1050-UPDATE-ACCOUNT` ran (cycle totals zeroed, interest added) | 49 (C62) |
| Account 50 | Record unchanged. Balance 1,945.87 before and after; cycle credit 1,501.75 and debit −47.88 not reset. SYSTRAN still holds its interest transaction of 18.77 (C63). |

Cause, as 03 F9 states: the `ELSE` that would update the last account ([CBACT04C.cbl:219-220](../app/cbl/CBACT04C.cbl#L219-L220)) never runs, because `PERFORM UNTIL END-OF-FILE = 'Y'` ([L188](../app/cbl/CBACT04C.cbl#L188)) stops as soon as the read sets end of file. `1050-UPDATE-ACCOUNT` ([L350-L356](../app/cbl/CBACT04C.cbl#L350-L356)) is performed only when the account number changes ([L196](../app/cbl/CBACT04C.cbl#L196)).

Inference (High): the last account's interest is written to SYSTRAN and reaches TRANSACT when COMBTRAN runs (02 §2.1), but it is never added to that account's balance.

## 5. New facts and what changes in 03

| # | Fact from the oracle | Evidence | Change in 03 |
|---|---|---|---|
| N1 | The 50 TCATBAL records created in the run have FILLER (bytes 29–50) = 22 zeros. `INITIALIZE` ([L504](../app/cbl/CBTRN02C.cbl#L504)) leaves FILLER alone, so the WORKING-STORAGE record keeps the FILLER of the last record read `INTO` it ([L474](../app/cbl/CBTRN02C.cbl#L474)). Line 1 read a file record, whose FILLER is zeros, before the first create (line 2). | C64 | P2: the "leftover content" inference is confirmed on this run. Fact, from the code ([L474-L478](../app/cbl/CBTRN02C.cbl#L474-L478)): `READ ... INTO` moves data only when the read succeeds, so every record created before the first successful TCATBAL read gets the initial WORKING-STORAGE content instead (spaces under GnuCOBOL, §6.4). Keep excluding it. |
| N2 | TRANSACT FILLER (bytes 331–350) is 20 spaces under GnuCOBOL. | C64 | O3 / Open Question 6: answered for GnuCOBOL only. Initial WORKING-STORAGE content is platform-dependent ([oracle/README.md](oracle/README.md)), so z/OS stays UNKNOWN. Keep excluding it. |
| N3 | In `acctdata.txt`, `ACCT-GROUP-ID` (bytes 113–122, [CVACT01Y.cpy:16](../app/cpy/CVACT01Y.cpy#L16)) is blank on all 50 records, and `ACCT-ADDR-ZIP` (bytes 103–112, [CVACT01Y.cpy:15](../app/cpy/CVACT01Y.cpy#L15)) holds `A000000000`. CBACT04C looks up DISCGRP by group ([CBACT04C.cbl:210](../app/cbl/CBACT04C.cbl#L210), [L416](../app/cbl/CBACT04C.cbl#L416)), misses for all 100 TCATBAL records, and falls back to `DEFAULT` ([L418](../app/cbl/CBACT04C.cbl#L418), [L437](../app/cbl/CBACT04C.cbl#L437)). | C65 | None in 03 (CBACT04C is outside its scope). No effect on this run's interest: `A000000000` and `DEFAULT` rates differ only for key `070001`, and TCATBAL holds only `010001` and `030001` (C66). Open Question 1. |
| N4 | When `ACCT-CURR-CYC-DEBIT` overflows from −9,999,999,999.00 by −1.00, the field is stored as `00000000000}`: zero with a negative sign. Same under all four settings in §6.3, which all use `-fsign=EBCDIC` (synthetic case D4-cd, C75). A rebuild that writes +0 (`{`) differs in that byte. IBM documents +0 for arithmetic results (§6.6 I6). | C75 | D4: marked compiler-dependent (§6.6). Open Question 4. |

Other 03 labels with new oracle evidence (labels unchanged):

| 03 rule | Evidence | Why the label stays |
|---|---|---|
| E7 "Inference (High): otherwise 0" | The 2-record prefix run has no rejects and ends with RC 0 (C78) | GnuCOBOL only; the z/OS default return code is not tested |
| P6 "Inference (Med): a numeric MOVE can normalize the sign" | TRANSACT bytes 1–304 equal the daily record on all 262 records (row 12), under all four settings (§6.3). An amount with no sign was normalized in a later run ([rebuild cases](oracle/out/cases/rules/transact.txt)) | The sign normalization the inference describes is compiler-option dependent; z/OS not tested |

Labels changed in 03:

| 03 location | Before | After |
|---|---|---|
| §3 note on the test-case column | Expected results: Inference (High), from the trace | Confirmed by the oracle (this doc), except the values in the next table |
| P2 confidence, FILLER | Inference (High) | Confirmed on GnuCOBOL (N1) |
| F1 basis | Sample case: Inference (High), from C20 | Sample case: confirmed by the oracle (§3) |
| F9 basis | Fact (C25) | Fact (C25), confirmed by the oracle (§4) |
| Open Questions 6 and 8 | Open | 6: answered for GnuCOBOL only (N2). 8: answered by this doc; a z/OS run would still be stronger (§7). |
| P2 FILLER basis on the production compiler | Inference (High), standard `INITIALIZE` rule | Inference (Med) on Day 3: IBM documentation not read. Now Inference (High): IBM documents it (§6.6 I7, I8). Confirmed on GnuCOBOL (N1, §6.4). |
| V3 (truncation part), D3, D4 | Inference (High), "IBM behaviour" | Inference (Med) on Day 3: IBM documentation not read. Now Inference (High), citing IBM (§6.6 I1–I5). Truncation shown on GnuCOBOL under four settings (§6.4). |
| P2 (record created before the first successful TCATBAL read), O3 | – | "compiler-dependent: confirm on the production compiler" (§6.5) |

Still trace-only, because they are internal values the oracle does not output:

| 03 claim | Why the oracle cannot see it | Status |
|---|---|---|
| V3: no record has `WS-TEMP-BAL` equal to the limit | `WS-TEMP-BAL` is WORKING-STORAGE; a record at the limit posts like any other | Inference (High), trace |
| V7: 1,519.87 before line 50 | intermediate value; the outcome (line 50 rejected, 102) is confirmed | Outcome confirmed; value: trace |
| D2: `WS-TEMP-BAL` = 2,468.09 for line 155 | intermediate value; its three inputs are confirmed by the `f1_upto154` run | Inputs confirmed; value: arithmetic |
| D3: max \|`WS-TEMP-BAL`\| 4,440.42 | intermediate value | Inference (High), trace |

## 6. Does the result depend on the compiler?

GnuCOBOL is not IBM Enterprise COBOL. This section checks which results could change with the compiler and which could not.

### 6.1 Capacities and bounds

A balance starts at its file value and changes only by `DALYTRAN-AMT`. So, in any record order, no value can exceed its largest start value plus the sum of the absolute values of all 300 amounts (153,600.12). `WS-TEMP-BAL` is cycle credit − cycle debit + amount ([CBTRN02C.cbl:403-405](../app/cbl/CBTRN02C.cbl#L403-L405)), so its bound adds both cycle start values. Script: [bounds.py](oracle/bounds.py) (C72).

| Field | PIC | Capacity | Bound in this run | Oracle final max \|value\| |
|---|---|---|---|---|
| `ACCT-CURR-BAL` | S9(10)V99 | 9,999,999,999.99 | 154,443.12 | 4,212.54 |
| `ACCT-CURR-CYC-CREDIT` | S9(10)V99 | 9,999,999,999.99 | 153,600.12 | 4,081.98 |
| `ACCT-CURR-CYC-DEBIT` | S9(10)V99 | 9,999,999,999.99 | 153,600.12 | 998.33 |
| `TRAN-CAT-BAL` | S9(9)V99 | 999,999,999.99 | 153,600.12 | 4,081.98 |
| `WS-TEMP-BAL` | S9(9)V99 | 999,999,999.99 | 153,600.12 | internal (trace: 4,440.42) |
| `WS-TRANSACTION-COUNT` | 9(9) | 999,999,999 | 300 | internal |
| `WS-REJECT-COUNT` | 9(9) | 999,999,999 | 300 | internal |

Every bound is below capacity, so no size error can occur in this run, whatever the compiler does with one (D3, D4). CBTRN02C has 8 arithmetic statements: 7 `ADD` and 1 `COMPUTE` that uses only `+` and `−` (C77). It has no `MULTIPLY`, `DIVIDE` or `ROUNDED`. Inference (High): intermediate-precision options (IBM `ARITH`, GnuCOBOL arithmetic-osvs) cannot change a sum of 2-decimal values this small. Turning OS/VS arithmetic off changed nothing (C57).

### 6.2 Bytes not compared with the trace

| File | Compared | Not compared | Why |
|---|---|---|---|
| DALYREJS | all 430 bytes of every record (rows 8, 9) | – | – |
| ACCOUNT | the three balance fields as values; every other byte against the input (rows 14–17) | the sign form of the three balance fields | a value compare treats +0 and −0 as equal (N4) |
| TCATBAL | keys, count, balance as values; all other bytes of the 50 records loaded from the file (rows 18–21) | the sign form of the balance; bytes 29–50 of the 50 records created in the run | a value compare treats +0 and −0 as equal; FILLER left over from WORKING-STORAGE (P2, N1) |
| TRANSACT | bytes 1–304 against the daily record (row 12) | bytes 305–330 (`TRAN-PROC-TS`, format only, row 13); bytes 331–350 (FILLER) | run clock; FILLER never set (O3) |
| SYSOUT | the two counts as numbers and the create-message keys (rows 1, 2, 22, 23) | the 9-digit format of the counts; the fixed start and end lines | the trace has counts, not their text |

### 6.3 Same program, four compiler settings

[run_compiler_check.sh](oracle/run_compiler_check.sh) builds CBTRN02C four times. It runs each build on the sample data and on the synthetic records (§6.4). Then it compares 7 outputs byte for byte with the `-std=ibm` build: RC, SYSOUT, stderr, DALYREJS, ACCOUNT, TCATBAL, TRANSACT. The clock is pinned with `COB_CURRENT_DATE`. GnuCOBOL still takes hundredths of a second from the real clock, so TRANSACT bytes 325–326 are masked. Every setting keeps `-fsign=EBCDIC`. It sets how the sign of a display number is read and written; without it the sample amounts are misread, so no other sign setting was run. The sign bytes written (N4) are therefore shown for this one sign setting.

| Setting | What it changes against `-std=ibm` | Sample: files identical | Synthetic: files identical |
|---|---|---|---|
| `-std=ibm` | the default build | – | – |
| `-std=mvs` | Both dialects set the same 13 behaviour options (C74). Otherwise they differ in reserved words, syntax support and `standard-define` (2 vs 3; the config files do not say what it controls: UNKNOWN). CBTRN02C has no compiler directives (C80). Inference (Med): nothing here changes how this program runs. A match is expected and is weak evidence. | 7 of 7 | 7 of 7 |
| `-std=default` | GnuCOBOL's own dialect; 11 of the 13 options differ (C74), including OS/VS arithmetic, `MOVE` and `PERFORM` rules, binary truncation and file assignment | 7 of 7 | 7 of 7 |
| `-std=ibm -fdefaultbyte=0` | WORKING-STORAGE items without `VALUE` start as X'00' instead of spaces and zeros | 6 of 7: TRANSACT bytes 331–350 differ on 262 of 262 records | 5 of 7: TRANSACT bytes 331–350 (8 of 8); TCATBAL bytes 29–50 of record `00000000001010001` only |

Counts: C73, C76. Apart from the masked bytes 325–326, which differ between every pair of runs, every TRANSACT byte outside the FILLER is identical under all four settings (C73, C76).

### 6.4 Synthetic records

[gen_synthetic.py](oracle/synthetic/gen_synthetic.py) writes 10 daily records for 8 accounts. Each case has its own account; layouts are from the copybooks. The D4-cc and D4-cd accounts are not realistic: the cycle credit and debit were chosen only so that V3 passes and the `ADD` can overflow. Two `SET` records (cases 4 and 6) are rejected with 102 under every setting. They leave `WS-TEMP-BAL` at 800,000,001.00 before D3a and D3b. Results: [check_synthetic.py](oracle/synthetic/check_synthetic.py) (C75).

| Case | 03 rule | Input | `-std=ibm`, `-std=mvs`, `-std=default` | `-fdefaultbyte=0` | Changes? |
|---|---|---|---|---|---|
| P2-init | P2 | first TCATBAL access of the run is a create (no successful read before it) | new record's FILLER: 22 spaces | 22 × X'00' | Yes |
| P2-left | P2 | update a record whose FILLER is `SYNTHETIC-FILLER-MARK1`, then create another key | new record's FILLER: `SYNTHETIC-FILLER-MARK1` | same | No |
| O3 | O3 | every posted record | TRANSACT FILLER: spaces | X'00' | Yes |
| D3a | V3, D3 | cycle credit 1,000,000,100.00, amount 10.00, limit 900,000,000.00; true `WS-TEMP-BAL` 1,000,000,110.00 | posted | posted | No |
| D3b | V3, D3 | same, limit 600,000,000.00 | posted | posted | No |
| D4-bal | D4 | `ACCT-CURR-BAL` 9,999,999,999.00 and `TRAN-CAT-BAL` 999,999,999.00, plus 999,999,999.99 | both 999,999,998.99 | same | No |
| D4-cc | D4 | `ACCT-CURR-CYC-CREDIT` 9,999,999,999.00 plus 1.00 | 0.00 | same | No |
| D4-cd | D4 | `ACCT-CURR-CYC-DEBIT` −9,999,999,999.00 plus −1.00 | −0.00, stored `00000000000}` (N4) | same | No |

How the D3 cases read: both post, so `WS-TEMP-BAL` held 110.00, and the high-order digits were dropped. Had the field kept its old value (800,000,001.00), D3b would be rejected. Had the full value been used, both would be rejected. So under every setting tried, V3 compares the truncated value. A transaction is wrongly posted when its true value exceeds the limit but the truncated value does not. That needs cycle credit − cycle debit + amount above 999,999,999.99; a value such as 1,500,000,000.00 truncates to 500,000,000.00 and is still rejected against a small limit.

### 6.5 Outcome

| 03 rule | Result changes between settings? | Change in 03 | Day 4 scope |
|---|---|---|---|
| P2, record created before the first successful TCATBAL read | Yes (FILLER) | marked "compiler-dependent: confirm on the production compiler" | risk |
| O3, TRANSACT FILLER | Yes | marked "compiler-dependent: confirm on the production compiler" | risk |
| P2, record created after a successful read | No | FILLER carry-over shown with a marker. Basis on the production compiler: lowered to Inference (Med) on Day 3, raised to Inference (High) from the IBM manuals (§6.6) | – |
| V3/D3, D4 overflow | No (truncation under all four settings) | Basis: lowered to Inference (Med) on Day 3, raised to Inference (High) from the IBM manuals (§6.6). Inference (Med): not compiler-dependent (§6.6). | risk: some over-limit transactions can post (§6.4) |
| N4, negative zero | No | D4 marked "compiler-dependent: confirm on the production compiler": IBM documents +0 for arithmetic results (§6.6) | risk for byte parity |

### 6.6 What IBM documents

Read on 2026-12-20. Page numbers are the printed ones; each link opens the PDF page (printed page + 28 in LR, + 36 in PG).

| Ref | Manual | Source |
|---|---|---|
| LR | Enterprise COBOL for z/OS 6.4 Language Reference, SC27-8713-03, Fourth edition (28 June 2024 update) | https://publibfp.dhe.ibm.com/epubs/pdf/igy6lr40.pdf |
| PG | Enterprise COBOL for z/OS 6.4 Programming Guide, SC27-8714-03, Fourth edition (28 June 2024 update) | https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf |

| # | Where | IBM text (quoted) | 03 rule |
|---|---|---|---|
| I1 | LR "SIZE ERROR phrases", [p. 296](https://publibfp.dhe.ibm.com/epubs/pdf/igy6lr40.pdf#page=324) | A size error occurs "When the absolute value of the result of an arithmetic evaluation, after decimal point alignment, exceeds the largest value that can be contained in the result field." | D3, D4 |
| I2 | LR "SIZE ERROR phrases", [p. 297](https://publibfp.dhe.ibm.com/epubs/pdf/igy6lr40.pdf#page=325) | "If the ON SIZE ERROR phrase is not specified and a size error condition occurs, truncation rules apply and the value of the affected resultant identifier is computed." | V3, D3, D4 |
| I3 | LR "Alignment rules" (starts p. 174), numeric items, [p. 175](https://publibfp.dhe.ibm.com/epubs/pdf/igy6lr40.pdf#page=203) | "The data is aligned on the assumed decimal point and, if necessary, truncated or padded with zeros." | D3, D4 |
| I4 | PG "Assigning arithmetic results (MOVE or COMPUTE)", [p. 34](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=70) | "When significant left-order digits would be lost in execution, the COMPUTE statement can detect the condition [...] If you do not specify the ON SIZE ERROR phrase, the assignment is carried out with truncation." | V3, D3 |
| I5 | PG "TRUNC", [p. 419](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=455); LR "USAGE clause", [p. 238](https://publibfp.dhe.ibm.com/epubs/pdf/igy6lr40.pdf#page=266) | "TRUNC(STD) applies only to USAGE BINARY receiving fields in MOVE statements and arithmetic expressions." With no USAGE clause, usage is "DISPLAY when the PICTURE clause contains only symbols other than G or N". The D3 and D4 fields have no USAGE clause ([CBTRN02C.cbl:187](../app/cbl/CBTRN02C.cbl#L187), [CVACT01Y.cpy:7-14](../app/cpy/CVACT01Y.cpy#L7-L14), [CVTRA01Y.cpy:9](../app/cpy/CVTRA01Y.cpy#L9)). | D3, D4 |
| I6 | PG "NUMPROC", [p. 392](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=428) | "Zoned decimal, signed overpunch: High-order 4 bits of the sign byte contain X'C' if a number is positive or 0, and X'D' if it is not." [...] "Data produced by COBOL arithmetic statements conforms to the IBM system standards described above." | D4, N4 |
| I7 | LR "INITIALIZE statement rules", [p. 352](https://publibfp.dhe.ibm.com/epubs/pdf/igy6lr40.pdf#page=380) | Excluded as receiving operands: "Elementary data items that have an explicit or implicit FILLER clause if the FILLER phrase is not specified." | P2 |
| I8 | LR "READ statement", INTO phrase, [p. 425](https://publibfp.dhe.ibm.com/epubs/pdf/igy6lr40.pdf#page=453) | "The implied MOVE statement does not occur if the execution of the READ statement was unsuccessful." | P2 |
| I9 | LR "PROGRAM-ID paragraph" (initial state), [p. 103](https://publibfp.dhe.ibm.com/epubs/pdf/igy6lr40.pdf#page=131); LR "VALUE clause", [p. 245](https://publibfp.dhe.ibm.com/epubs/pdf/igy6lr40.pdf#page=273) | "If a VALUE clause is not associated with a data item, the initial value of the data item is undefined." / "If the initial value is not explicitly specified, the value is unpredictable." | P2, O3 |
| I10 | PG "Checking for incompatible data (numeric class test)", [p. 53](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=89); PG "NUMCHECK", [pp. 388](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=424), [389](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=425), [391](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=427), [392](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=428) | "When you give an item a value that is incompatible with its data description, references to that item in the PROCEDURE DIVISION are undefined and your results are unpredictable." NUMCHECK makes the compiler generate "implicit numeric class tests" (p. 388); "Default is: NONUMCHECK" (p. 389); with MSG "the affected statements will still be executed" (p. 391); with ABD "a terminating message is issued that causes an abend." (p. 392) | 03 §3.6 (non-numeric amount) |
| I11 | PG "INVDATA", [p. 376](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=412); PG "NUMPROC", [p. 393](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=429) | "The INVDATA option tells the compiler whether the data in USAGE DISPLAY and PACKED-DECIMAL data items is valid, and if not, what the behavior of the compiler should be." / "Sign representation is affected not only by the NUMPROC option, but also by the NUMCLS installation option." | 03 §3.6, D4 |

What changes in 03:

| 03 rule | What IBM says | Depends on a compiler option? | Label in 03 | Day 4 scope |
|---|---|---|---|---|
| V3 (truncation part), D3, D4 (value) | Without `ON SIZE ERROR` the result is truncated; high-order (left-order) digits are lost (I1–I4) | Inference (Med): no. No option named for these fields in the pages read: TRUNC covers only binary receivers, and these fields are DISPLAY (I5) | Inference (High), was Med. Not run on z/OS; GnuCOBOL agrees (§6.4) | risk (business, not compiler) |
| D4, sign of a negative result truncated to zero (N4) | Arithmetic results carry X'C' (positive) for 0 (I6). A truncated result is not addressed. | IBM says NUMPROC "affects sign processing" ([PG p. 53](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=89)) and that the NUMCLS installation option also affects sign representation (I11); their effect on this case is not stated | Inference (Med): z/OS writes +0 (`{`), where GnuCOBOL writes −0 (`}`). **compiler-dependent** | risk |
| P2, `INITIALIZE` leaves FILLER | FILLER items are not receivers without the FILLER phrase (I7) | No | Inference (High), was Med | – |
| P2, record created after a successful read | `READ ... INTO` moves the record only when the read succeeds (I8), so FILLER keeps the last successfully read record's bytes | No | Inference (High) | – |
| P2, record created before the first successful read; O3 | Initial value without `VALUE` is undefined (I9) | Not defined by the language; under GnuCOBOL it changes with `-fdefaultbyte` (§6.3) | unchanged: UNKNOWN on z/OS, **compiler-dependent** | risk (excluded bytes) |
| 03 §3.6, non-numeric `DALYTRAN-AMT` | Results are undefined; NUMCHECK decides whether there is a check (default: none) and whether it warns or abends (I10); INVDATA bears on invalid DISPLAY data (I11) | Yes (NUMCHECK, INVDATA) | Inference (Low), was Med. **compiler-dependent** | risk |

These are the 6.4 manuals. The production compiler, version and options are UNKNOWN (Open Question 5). The I2 and I7 sentences appear word for word in the 6.3 Language Reference (SC27-8713-02, https://publibfp.dhe.ibm.com/epubs/pdf/igy6lr30.pdf). PG [p. 242](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=278) ties the TRAP runtime option to `ON SIZE ERROR` handling; CBTRN02C codes no `ON SIZE ERROR` (C81). Inference (Med): TRAP does not change this program's results; the page does not address TRAP without `ON SIZE ERROR`.

The build spec carries these risks: [05b §6](05b-build-spec-cbtrn02c.md#6-risks-size-expansion).

## 7. Limits of this oracle

| Limit | Effect |
|---|---|
| GnuCOBOL, not IBM Enterprise COBOL; Berkeley DB, not VSAM; ASCII, not EBCDIC | Inference (High): same results on z/OS for the compared bytes on this data. The programs use only plain MOVE/ADD/COMPUTE, keyed READ/WRITE/REWRITE and INITIALIZE, all with 2-decimal fields. No value nears its capacity (§6.1), and results did not change across four compiler settings (§6.3). Not proven. |
| Initial WORKING-STORAGE content | Differs by setting (§6.3) and by platform: it decides the TRANSACT FILLER (N2), and the TCATBAL FILLER whenever a run starts with a create (N1, §6.4). |
| Sample data plus 10 synthetic records | Of the paths 03 §5.2 lists as needing synthetic records, only D3/D4 overflow and the P2 FILLER cases were run here (§6.4). The others, except the non-numeric amount, were run later with the [rebuild's cases](rebuild/README.md#does-it-match-the-original). |
| One extra shim for CBACT04C (PARM driver) | It passes the JCL PARM text; CBACT04C uses it only for the SYSTRAN `TRAN-ID` prefix ([CBACT04C.cbl:475-479](../app/cbl/CBACT04C.cbl#L475-L479)). Every SYSTRAN ID starts with `2022071800` (C67). |

## 8. Open Questions

| # | Question | Evidence |
|---|---|---|
| 1 | Is `A000000000` in `ACCT-ADDR-ZIP` meant to be the account group? All 50 ZIPs hold it and all 50 group IDs are blank. Inference (Med): the sample records are shifted by 10 bytes in that area. UNKNOWN; it decides which DISCGRP rates apply. | N3, C65 |
| 2 | What does the production compiler put in the TRANSACT FILLER and in the FILLER of a TCATBAL record created before the first successful TCATBAL read? GnuCOBOL: spaces, or X'00' with `-fdefaultbyte=0`. UNKNOWN on z/OS (03 Open Question 6). | N2, §6.4 |
| 3 | What does IBM document for: a size error with no `ON SIZE ERROR` (D3, D4); `INITIALIZE` without `WITH FILLER` (P2); the initial content of WORKING-STORAGE without `VALUE` (O3)? Answered from the 6.4 manuals (§6.6): truncation (I2–I4); FILLER is skipped (I7); the initial content is undefined (I9). Still open: Open Questions 2, 4 and 5. | §6.6 |
| 4 | On the production compiler, does a negative result truncated to zero keep its negative sign (N4)? IBM documents X'C' (positive) for zero results of arithmetic statements but does not address a truncated result (§6.6 I6). UNKNOWN until run on the production compiler. | N4, §6.6 |
| 5 | Which compiler, version and options (NUMPROC, NUMCHECK, INVDATA, TRUNC, TRAP, and the NUMCLS installation option) does production use? §6.6 is based on the 6.4 manuals. UNKNOWN. | §6.6 |

---

## Appendix – Count commands

Run from the repo root after `assessment/oracle/run_all.sh`, which makes every oracle run used here (`cbtrn02c`, `f1_upto154`, `f1_no154`, `prefix2`, `osvs_off`, `cbact04c`, and the `compiler/` runs of §6). C74 reads the GnuCOBOL configuration files installed in `/etc/gnucobol`. Inside table cells, `\|` stands for a plain `|`.

| ID | Command | Result |
|---|---|---|
| C51 | `python3 -I assessment/oracle/compare_cbtrn02c.py \| tail -1` | 24 MATCH, 0 MISMATCH |
| C52 | `grep -E 'PROCESSED\|REJECTED' assessment/oracle/out/cbtrn02c/sysout.txt; cat assessment/oracle/out/cbtrn02c/rc.txt` | 300; 38; RC 4 |
| C53 | `for f in transact tcatbal dalyrejs; do awk -v f=$f 'END{print f, NR}' assessment/oracle/out/cbtrn02c/$f.txt; done; grep -c 'not found' assessment/oracle/out/cbtrn02c/sysout.txt` | transact 262, tcatbal 100, dalyrejs 38; 50 create messages |
| C54 | `python3 -I assessment/oracle/show.py prefix2 acct 00000000007 00000000020; python3 -I assessment/oracle/show.py prefix2 tcat 00000000007010001 00000000020030001` | account 7: balance 697.77, cycle credit 504.77; account 20: cycle debit −919.00; TCATBAL 504.77 and −919.00 |
| C55 | `git status --porcelain -- app \| wc -l` | 0 |
| C56 | `cobc -fsyntax-only -std=ibm -fsign=EBCDIC -I app/cpy app/cbl/CBTRN02C.cbl app/cbl/CBACT04C.cbl 2>&1 \| wc -l` | 0 |
| C57 | `n=0; for f in acctdata tcatbal dalyrejs sysout rc; do cmp -s assessment/oracle/out/cbtrn02c/$f.txt assessment/oracle/out/osvs_off/$f.txt && n=$((n+1)); done; echo "$n files same"; diff <(cut -c1-304 assessment/oracle/out/cbtrn02c/transact.txt) <(cut -c1-304 assessment/oracle/out/osvs_off/transact.txt) \| wc -l` (TRANSACT compared without the timestamp and FILLER) | 5 files same; TRANSACT: 0 differing lines |
| C58 | `grep -lE 'ABENDING\|CEE3ABD SHIM' assessment/oracle/out/*/sysout.txt \| wc -l; cat assessment/oracle/out/*/stderr.txt \| wc -c` | 0; 0 |
| C59 | `T=$(mktemp -d) && cp -r assessment/oracle/out/cbtrn02c/. $T && sed -i '5s/0102/0103/' $T/dalyrejs.txt && python3 -I assessment/oracle/compare_cbtrn02c.py $T \| tail -1; rm -rf $T` (changes one reject reason in a copy) | 22 MATCH, 2 MISMATCH |
| C60 | `python3 -I assessment/oracle/show.py f1_upto154 acct 00000000007` | limit 2,065.00; cycle credit 933.10; cycle debit −579.88 |
| C61 | `for r in cbtrn02c f1_no154; do echo $r rejected $(grep -c '^0000000502617711' assessment/oracle/out/$r/dalyrejs.txt) posted $(grep -c '^0000000502617711' assessment/oracle/out/$r/transact.txt); done` (`0000000502617711` = TRAN-ID of line 155) | cbtrn02c: rejected 1, posted 0; f1_no154: rejected 0, posted 1 |
| C62 | `python3 -I assessment/oracle/check_f9.py \| sed -n '1,2p;4,5p'` | 100 TCATBAL records, 50 accounts, last 50; SYSTRAN 50 = recomputed 50; 49 updated; not updated: 50; F9 CONFIRMED |
| C63 | `python3 -I assessment/oracle/check_f9.py \| grep 'account 00000000050'` | balance 1945.87 → 1945.87; interest 18.77; cycle 1501.75 / −47.88 unchanged |
| C64 | `python3 -I assessment/oracle/compare_cbtrn02c.py \| grep FILLER` | TRANSACT FILLER (331-350): spaces; FILLER (29-50) of the 50 created TCATBAL records: zeros |
| C65 | `grep -c 'DISCLOSURE GROUP RECORD MISSING' assessment/oracle/out/cbact04c/sysout.txt; cut -c113-122 app/data/ASCII/acctdata.txt \| sort \| uniq -c; cut -c103-112 app/data/ASCII/acctdata.txt \| sort \| uniq -c` | 100 misses; 50 blank group IDs; 50 × `A000000000` in the ZIP |
| C66 | `cut -c12-17 assessment/oracle/out/cbtrn02c/tcatbal.txt \| sort \| uniq -c; awk '{k=substr($0,11,6); r=substr($0,17,6)} /^A000000000/{a[k]=r} /^DEFAULT/{d[k]=r} END{for(k in a) if(a[k]!=d[k]) print "rate differs:", k}' app/data/ASCII/discgrp.txt` | 50 × `010001`, 50 × `030001`; rate differs only for `070001` |
| C67 | `cut -c1-10 assessment/oracle/out/cbact04c/systran.txt \| sort \| uniq -c` | 50 × `2022071800` |
| C68 | `comm -3 <(cut -c1-16 assessment/oracle/out/cbtrn02c/dalyrejs.txt \| sort) <(cut -c1-16 assessment/oracle/out/f1_no154/dalyrejs.txt \| sort); grep -n '^0000000781512834' app/data/ASCII/dailytran.txt \| cut -d: -f1; sed -n 243p app/data/ASCII/dailytran.txt \| cut -c263-278 \| grep -f - app/data/ASCII/cardxref.txt \| cut -c26-36; grep REJECTED assessment/oracle/out/f1_no154/sysout.txt` | only in `cbtrn02c`: `0000000502617711`; only in `f1_no154`: `0000000781512834`, at line 243, account `00000000007`; 38 rejects |
| C69 | `cat assessment/oracle/out/cbtrn02c/compiler.txt` | `cobc (GnuCOBOL) 3.1.2.0`; handler BDB; `gnucobol3 3.1.2-5.1ubuntu1`; `Ubuntu 24.04.5 LTS` |
| C70 | `awk '{print length($0)}' app/data/ASCII/cardxref.txt \| sort \| uniq -c` | 50 lines, all 36 bytes |
| C72 | `python3 -I assessment/oracle/bounds.py` | 300 records; sum 153,600.12; bounds 154,443.12, 153,600.12 and 300; final max 4,212.54, 4,081.98, 998.33; size error possible: False |
| C73 | `cat assessment/oracle/out/compiler/summary.txt` | std-mvs and std-default: 7 of 7 on both data sets; ibm-defaultbyte0: sample 6 of 7 (transact), synthetic 5 of 7 (tcatbal, transact) |
| C74 | `K='^(arithmetic-osvs\|binary-truncate\|binary-size\|binary-byteorder\|move-ibm\|perform-osvs\|hostsign\|assign-clause\|filename-mapping\|complex-odo\|indirect-redefines\|larger-redefines-ok\|sticky-linkage)'; eff() { cat "$@" \| grep -E "$K" \| awk '{v[$1]=$2} END {for (k in v) print k, v[k]}' \| sort; }; G=/etc/gnucobol; diff <(eff $G/ibm-strict.conf $G/lax.conf-inc) <(eff $G/mvs-strict.conf $G/lax.conf-inc) \| grep -c '^<'; diff <(eff $G/ibm-strict.conf $G/lax.conf-inc) <(eff $G/default.conf) \| grep -c '^<'` (13 options; `ibm.conf` and `mvs.conf` are their strict file plus `lax.conf-inc`, read last) | ibm vs mvs: 0 differ; ibm vs default: 11 differ |
| C75 | `python3 -I assessment/oracle/synthetic/check_synthetic.py` | every setting: RC 4; records 4 and 6 rejected with 0102; D3a and D3b posted; D4 results 999,999,998.99 and 0, cycle debit `00000000000}`; P2-left FILLER `SYNTHETIC-FILLER-MARK1`. P2-init and O3 FILLER: spaces, X00 under ibm-defaultbyte0 |
| C76 | `cd assessment/oracle/out/compiler && for d in sample synthetic; do diff -a <(cut -c1-324,327-330 std-ibm/$d/transact.txt) <(cut -c1-324,327-330 ibm-defaultbyte0/$d/transact.txt) \| grep -ac '^<'; diff -a <(cut -c331-350 std-ibm/$d/transact.txt) <(cut -c331-350 ibm-defaultbyte0/$d/transact.txt) \| grep -ac '^<'; done; diff -a std-ibm/synthetic/tcatbal.txt ibm-defaultbyte0/synthetic/tcatbal.txt \| grep -a '^<' \| cut -c3-19` (per data set, first count: TRANSACT bytes 1–330 with 325–326 masked; second: bytes 331–350) | sample: 0 and 262 differing lines; synthetic: 0 and 8; TCATBAL: only key `00000000001010001` |
| C77 | `grep -cE '^ {7}[^*].*\b(ADD\|COMPUTE)\b' app/cbl/CBTRN02C.cbl; grep -cE '^ {7}[^*].*\b(SUBTRACT\|MULTIPLY\|DIVIDE\|ROUNDED)\b' app/cbl/CBTRN02C.cbl` | 8; 0 |
| C78 | `cat assessment/oracle/out/prefix2/rc.txt; wc -l < assessment/oracle/out/prefix2/dalyrejs.txt` | RC 0; 0 rejects |
| C79 | `cobc -fsyntax-only -Wall -std=ibm -fsign=EBCDIC -I app/cpy app/cbl/CBTRN02C.cbl 2>&1 \| grep -c 'warning:'; cobc -fsyntax-only -Wall -std=ibm -fsign=EBCDIC -I app/cpy app/cbl/CBTRN02C.cbl 2>&1 \| grep -o 'CBTRN02C.cbl:[0-9]*: warning: precision'` | 1 warning, at CBTRN02C.cbl:403 |
| C80 | `grep -c '>>' app/cbl/CBTRN02C.cbl` | 0 |
| C81 | `grep -ci 'size error' app/cbl/CBTRN02C.cbl` | 0 |
