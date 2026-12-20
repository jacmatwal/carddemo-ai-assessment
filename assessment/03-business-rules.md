# 03 – Business Rules: CBTRN02C, Daily Transaction Posting (Day 2)

Program: [CBTRN02C.cbl](../app/cbl/CBTRN02C.cbl) (731 lines), run by job POSTTRAN ([POSTTRAN.jcl:23](../app/jcl/POSTTRAN.jcl#L23)). It reads the daily transaction file. Each record is either rejected with a reason code or posted to three VSAM files.
Rules are numbered by type: **V** validation, **P** posting/calculation, **E** error handling/control, **O** output, **D** data types. Facts cite code. Inferences are labelled. Numbers come from the [Appendix](#appendix--count-commands).

## 1. Inputs, outputs and resolved layouts

### 1.1 Files

| DD | Organization / access | Open mode | Record (copybook) | Key | Dataset in POSTTRAN |
|---|---|---|---|---|---|
| DALYTRAN | sequential | INPUT ([L238](../app/cbl/CBTRN02C.cbl#L238)) | `DALYTRAN-RECORD` ([COPY L102](../app/cbl/CBTRN02C.cbl#L102) → [CVTRA06Y.cpy:4-18](../app/cpy/CVTRA06Y.cpy#L4-L18)) | – | DALYTRAN.PS |
| XREFFILE | indexed, random | INPUT ([L275](../app/cbl/CBTRN02C.cbl#L275)) | `CARD-XREF-RECORD` ([L112](../app/cbl/CBTRN02C.cbl#L112) → [CVACT03Y.cpy:4-8](../app/cpy/CVACT03Y.cpy#L4-L8)) | card number | CARDXREF.VSAM.KSDS |
| ACCTFILE | indexed, random | I-O ([L311](../app/cbl/CBTRN02C.cbl#L311)) | `ACCOUNT-RECORD` ([L121](../app/cbl/CBTRN02C.cbl#L121) → [CVACT01Y.cpy:4-17](../app/cpy/CVACT01Y.cpy#L4-L17)) | account ID | ACCTDATA.VSAM.KSDS |
| TCATBALF | indexed, random | I-O ([L329](../app/cbl/CBTRN02C.cbl#L329)) | `TRAN-CAT-BAL-RECORD` ([L126](../app/cbl/CBTRN02C.cbl#L126) → [CVTRA01Y.cpy:4-10](../app/cpy/CVTRA01Y.cpy#L4-L10)) | account + type + category | TCATBALF.VSAM.KSDS |
| TRANFILE | indexed, random | **OUTPUT** ([L256](../app/cbl/CBTRN02C.cbl#L256)) | `TRAN-RECORD` ([L107](../app/cbl/CBTRN02C.cbl#L107) → [CVTRA05Y.cpy:4-18](../app/cpy/CVTRA05Y.cpy#L4-L18)) | transaction ID | TRANSACT.VSAM.KSDS |
| DALYREJS | sequential | OUTPUT ([L293](../app/cbl/CBTRN02C.cbl#L293)) | `REJECT-RECORD` (inline, [L176-L182](../app/cbl/CBTRN02C.cbl#L176-L182)) | – | DALYREJS(+1) |

SELECT clauses: [L29-L61](../app/cbl/CBTRN02C.cbl#L29-L61). DD-to-dataset mapping: [POSTTRAN.jcl:28-42](../app/jcl/POSTTRAN.jcl#L28-L42).

### 1.2 Fields used by the rules

Offsets are 1-based byte positions in the record.

| Field | PIC | Offset | Meaning in rules | Source |
|---|---|---|---|---|
| `DALYTRAN-ID` | X(16) | 1–16 | becomes `TRAN-ID`, the TRANSACT key | [CVTRA06Y.cpy:5](../app/cpy/CVTRA06Y.cpy#L5) |
| `DALYTRAN-TYPE-CD` | X(2) | 17–18 | part of category-balance key | [CVTRA06Y.cpy:6](../app/cpy/CVTRA06Y.cpy#L6) |
| `DALYTRAN-CAT-CD` | 9(4) | 19–22 | part of category-balance key | [CVTRA06Y.cpy:7](../app/cpy/CVTRA06Y.cpy#L7) |
| `DALYTRAN-AMT` | S9(9)V99 zoned | 133–143 | signed amount, 2 implied decimals, sign in last byte | [CVTRA06Y.cpy:10](../app/cpy/CVTRA06Y.cpy#L10) |
| `DALYTRAN-CARD-NUM` | X(16) | 263–278 | lookup key into CARDXREF | [CVTRA06Y.cpy:15](../app/cpy/CVTRA06Y.cpy#L15) |
| `DALYTRAN-ORIG-TS` | X(26) | 279–304 | first 10 bytes compared with account expiry | [CVTRA06Y.cpy:16](../app/cpy/CVTRA06Y.cpy#L16) |
| `DALYTRAN-PROC-TS` | X(26) | 305–330 | **not referenced** by CBTRN02C (C3) | [CVTRA06Y.cpy:17](../app/cpy/CVTRA06Y.cpy#L17) |
| `XREF-ACCT-ID` | 9(11) | 26–36 | account for the card | [CVACT03Y.cpy:7](../app/cpy/CVACT03Y.cpy#L7) |
| `ACCT-CURR-BAL` | S9(10)V99 | 13–24 | running balance | [CVACT01Y.cpy:7](../app/cpy/CVACT01Y.cpy#L7) |
| `ACCT-CREDIT-LIMIT` | S9(10)V99 | 25–36 | limit for V3 | [CVACT01Y.cpy:8](../app/cpy/CVACT01Y.cpy#L8) |
| `ACCT-EXPIRAION-DATE` (sic) | X(10) | 59–68 | expiry for V4 | [CVACT01Y.cpy:11](../app/cpy/CVACT01Y.cpy#L11) |
| `ACCT-CURR-CYC-CREDIT` / `-DEBIT` | S9(10)V99 each | 79–90 / 91–102 | cycle totals for V3, updated by P5 | [CVACT01Y.cpy:13-14](../app/cpy/CVACT01Y.cpy#L13-L14) |
| `TRAN-CAT-BAL` | S9(9)V99 | 18–28 | category balance | [CVTRA01Y.cpy:9](../app/cpy/CVTRA01Y.cpy#L9) |
| `WS-TEMP-BAL` | S9(9)V99 | WS | V3 work field. One digit smaller than the S9(10)V99 operands | [CBTRN02C.cbl:187](../app/cbl/CBTRN02C.cbl#L187) |

Only two `REDEFINES` exist ([L135](../app/cbl/CBTRN02C.cbl#L135), [L160](../app/cbl/CBTRN02C.cbl#L160)): a file-status display helper and the timestamp layout. Neither carries business data. The only 88-levels are `APPL-AOK`/`APPL-EOF` ([L142-L144](../app/cbl/CBTRN02C.cbl#L142-L144)). Counts: C16, C17.

## 2. Control flow

All control flow is `PERFORM` of single paragraphs. There is no `GO TO`, `PERFORM … THRU`, `ALTER` or `EVALUATE` (C1).

```mermaid
flowchart TD
    OPEN["Open 6 files<br/>status not 00: abend 999"] --> READ{"Read DALYTRAN"}
    READ -->|status 10| END["Close files, display counts<br/>RC = 4 if any reject"]
    READ -->|other non-00| ABEND["Abend 999"]
    READ -->|00| V1{"V1 card in XREF?"}
    V1 -->|no| R100["reason 100"]
    V1 -->|yes| V2{"V2 account found?"}
    V2 -->|no| R101["reason 101"]
    V2 -->|yes| V3{"V3 limit >= cyc credit - cyc debit + amt?"}
    V3 -->|no| R102["reason 102"]
    V3 -->|yes| V4{"V4 expiry >= orig date?"}
    R102 --> V4
    V4 -->|no| R103["reason 103<br/>overwrites 102"]
    V4 -->|yes| CHK{"reason = 0?"}
    R103 --> CHK
    R100 --> REJ
    R101 --> REJ
    CHK -->|no| REJ["Write reject record<br/>reject count + 1"]
    CHK -->|yes| POST["P1-P3 TCATBAL create/update<br/>P4-P5 ACCOUNT rewrite<br/>P6 TRANSACT write"]
    REJ --> READ
    POST --> READ
```

Sources: main loop [L202-L219](../app/cbl/CBTRN02C.cbl#L202-L219); validation sequence [L370-L378](../app/cbl/CBTRN02C.cbl#L370-L378); posting sequence [L440-L442](../app/cbl/CBTRN02C.cbl#L440-L442); end of job [L221-L234](../app/cbl/CBTRN02C.cbl#L221-L234); open paragraphs [L236-L343](../app/cbl/CBTRN02C.cbl#L236-L343) (6 OPENs, C19).

## 3. Rules catalog

### 3.1 Validation (reject reasons)

| ID | Rule | Source | Basis |
|---|---|---|---|
| V1 | The card number on the daily record must exist in CARDXREF. If not: reason **100**, "INVALID CARD NUMBER FOUND". | [L380-L392](../app/cbl/CBTRN02C.cbl#L380-L392) | Fact |
| V2 | The account linked to the card (`XREF-ACCT-ID`) must exist in ACCTDATA. If not: reason **101**, "ACCOUNT RECORD NOT FOUND". Checked only if V1 passed. | [L371-L376](../app/cbl/CBTRN02C.cbl#L371-L376), [L393-L399](../app/cbl/CBTRN02C.cbl#L393-L399) | Fact |
| V3 | Over-limit test: `WS-TEMP-BAL = ACCT-CURR-CYC-CREDIT − ACCT-CURR-CYC-DEBIT + DALYTRAN-AMT`. The record passes if `ACCT-CREDIT-LIMIT >= WS-TEMP-BAL` (equal passes). Otherwise reason **102**, "OVERLIMIT TRANSACTION". `ACCT-CURR-BAL` is not part of the test. | [L403-L413](../app/cbl/CBTRN02C.cbl#L403-L413) | Fact |
| V4 | Expiry test: the record passes if `ACCT-EXPIRAION-DATE >= DALYTRAN-ORIG-TS(1:10)`, an alphanumeric comparison of 10 characters (the expiry day itself passes). Otherwise reason **103**, "TRANSACTION RECEIVED AFTER ACCT EXPIRATION". | [L414-L420](../app/cbl/CBTRN02C.cbl#L414-L420) | Fact |
| V5 | V3 and V4 are both evaluated. When both fail, 103 overwrites 102, so the reject record shows only 103. | [L407-L420](../app/cbl/CBTRN02C.cbl#L407-L420) | Fact |
| V6 | Reason and description are reset to 0 / spaces before each record. Reason ≠ 0 after validation: write a reject record, add 1 to the reject count, and change no master file. Reason = 0: post (P1–P6). | [L208-L216](../app/cbl/CBTRN02C.cbl#L208-L216) | Fact |
| V7 | V3 reads the account record fresh for every daily record ([L395](../app/cbl/CBTRN02C.cbl#L395)). Postings rewrite it ([L554](../app/cbl/CBTRN02C.cbl#L554)). So a record's V3 result depends on every earlier posting to the same account in the run, and processing order matters. | [L395](../app/cbl/CBTRN02C.cbl#L395), [L554](../app/cbl/CBTRN02C.cbl#L554) | Fact |

### 3.2 Posting and calculation (valid records only)

| ID | Rule | Source | Basis |
|---|---|---|---|
| P1 | Category-balance key = (`XREF-ACCT-ID`, `DALYTRAN-TYPE-CD`, `DALYTRAN-CAT-CD`). The account comes from the card cross-reference; the daily record has no account field. | [L469-L471](../app/cbl/CBTRN02C.cbl#L469-L471) | Fact |
| P2 | No TCATBAL record for the key (status 23): create one. The record is `INITIALIZE`d, the key is set, and the balance becomes `0 + DALYTRAN-AMT`. | [L474-L479](../app/cbl/CBTRN02C.cbl#L474-L479), [L495-L510](../app/cbl/CBTRN02C.cbl#L495-L510) | Fact |
| P3 | TCATBAL record exists: `TRAN-CAT-BAL = TRAN-CAT-BAL + DALYTRAN-AMT`, then REWRITE. | [L526-L528](../app/cbl/CBTRN02C.cbl#L526-L528) | Fact |
| P4 | `ACCT-CURR-BAL = ACCT-CURR-BAL + DALYTRAN-AMT` for every posted amount, whatever its sign. | [L547](../app/cbl/CBTRN02C.cbl#L547) | Fact |
| P5 | `DALYTRAN-AMT >= 0` is added to `ACCT-CURR-CYC-CREDIT`; `< 0` is added to `ACCT-CURR-CYC-DEBIT`. The debit total therefore builds up as a negative number. Zero goes to credit. | [L548-L552](../app/cbl/CBTRN02C.cbl#L548-L552) | Fact |
| P6 | The TRANSACT record copies 12 fields (C18) one to one from the daily record. `TRAN-PROC-TS` is set from the system clock (`FUNCTION CURRENT-DATE`), formatted `YYYY-MM-DD-HH.MM.SS.hh0000`. The input `DALYTRAN-PROC-TS` is ignored. This differs from the `ORIG-TS` format in the sample data (`2022-06-10 19:27:53.000000`, D5), so one TRANSACT record holds two timestamp formats. | [L425-L438](../app/cbl/CBTRN02C.cbl#L425-L438), [L692-L705](../app/cbl/CBTRN02C.cbl#L692-L705) | Fact. Inference (High): `hh` is hundredths of a second, per the standard `CURRENT-DATE` layout |
| P7 | Update order per posted record: TCATBAL, then ACCOUNT, then TRANSACT write. | [L440-L442](../app/cbl/CBTRN02C.cbl#L440-L442) | Fact |
| P8 | The cycle totals used by V3 are zeroed by the interest job (CBACT04C), not by CBTRN02C. So V3 measures activity since the last interest run. | [CBACT04C.cbl:350-354](../app/cbl/CBACT04C.cbl#L350-L354) | Fact (reset). Inference (Med): "cycle" = interest period, from the field names |

### 3.3 Error handling and job control

| ID | Rule | Source | Basis |
|---|---|---|---|
| E1 | Any OPEN or CLOSE with status ≠ `00` stops the job: `CALL 'CEE3ABD'` with abend code 999, timing 0. | e.g. [L236-L252](../app/cbl/CBTRN02C.cbl#L236-L252), [L707-L711](../app/cbl/CBTRN02C.cbl#L707-L711) | Fact |
| E2 | DALYTRAN read: `00` = process, `10` = end of file, anything else = abend. | [L345-L369](../app/cbl/CBTRN02C.cbl#L345-L369) | Fact |
| E3 | TCATBAL read: `00` or `23` continue, anything else = abend. TCATBAL WRITE or REWRITE ≠ `00` = abend. | [L481-L493](../app/cbl/CBTRN02C.cbl#L481-L493), [L512-L524](../app/cbl/CBTRN02C.cbl#L512-L524), [L530-L542](../app/cbl/CBTRN02C.cbl#L530-L542) | Fact |
| E4 | TRANSACT WRITE ≠ `00` (for example a duplicate `TRAN-ID`) = abend. By then TCATBAL and ACCOUNT have already been updated for that record (P7). | [L562-L578](../app/cbl/CBTRN02C.cbl#L562-L578) | Fact. Inference (High): batch VSAM has no rollback, so those two updates stay |
| E5 | Account REWRITE `INVALID KEY` sets reason **109** after the post decision. Nothing reads it afterwards: the transaction is still written and not counted as a reject. ACCTFILE status is not checked after the REWRITE. | [L554-L559](../app/cbl/CBTRN02C.cbl#L554-L559), [L440-L442](../app/cbl/CBTRN02C.cbl#L440-L442) | Fact. Inference (High): unreachable in practice, because V2 read the same key moments earlier |
| E6 | XREF and ACCOUNT reads test only `INVALID KEY`, not FILE STATUS. V3 and V4 sit inside the ACCOUNT read's `NOT INVALID KEY` branch. | [L383-L391](../app/cbl/CBTRN02C.cbl#L383-L391), [L395-L421](../app/cbl/CBTRN02C.cbl#L395-L421) | Fact. Inference (Med): on an I/O error that is not an invalid-key condition, neither branch runs, the reason stays 0, V3/V4 are skipped, and the record is posted with the XREF/ACCOUNT data left from the previous record |
| E7 | `RETURN-CODE = 4` if at least one record was rejected; otherwise unchanged (0). | [L229-L231](../app/cbl/CBTRN02C.cbl#L229-L231) | Fact |
| E8 | The error path of the DALYREJS close displays `XREFFILE-STATUS`, not `DALYREJS-STATUS`. | [L637-L653](../app/cbl/CBTRN02C.cbl#L637-L653) | Fact |
| E9 | "Processed" count includes rejected records. Both counts are DISPLAYed at the end. | [L206](../app/cbl/CBTRN02C.cbl#L206), [L214](../app/cbl/CBTRN02C.cbl#L214), [L227-L228](../app/cbl/CBTRN02C.cbl#L227-L228) | Fact |
| E10 | Reject-file WRITE ≠ `00` = abend. | [L446-L465](../app/cbl/CBTRN02C.cbl#L446-L465) | Fact |

### 3.4 Output layout

| ID | Rule | Source | Basis |
|---|---|---|---|
| O1 | Reject record (430 bytes) = the 350-byte daily record unchanged + `WS-VALIDATION-FAIL-REASON` 9(4) + `WS-VALIDATION-FAIL-REASON-DESC` X(76). The JCL agrees: `LRECL=430`. | [L176-L182](../app/cbl/CBTRN02C.cbl#L176-L182), [L446-L451](../app/cbl/CBTRN02C.cbl#L446-L451), [POSTTRAN.jcl:36](../app/jcl/POSTTRAN.jcl#L36) | Fact |
| O2 | TRANSACT is opened `OUTPUT`, not `I-O` or `EXTEND`. | [L256](../app/cbl/CBTRN02C.cbl#L256) | Fact. Effect on a non-empty KSDS: UNKNOWN (Open Question 3) |
| O3 | `TRAN-RECORD` is never `INITIALIZE`d or moved as a whole. Its 20-byte FILLER keeps whatever was in WORKING-STORAGE. | [CVTRA05Y.cpy:18](../app/cpy/CVTRA05Y.cpy#L18), [L425-L438](../app/cbl/CBTRN02C.cbl#L425-L438) | Fact. Content: UNKNOWN (compiler-option dependent) |

### 3.5 Data-type rules a rebuild must match

| ID | Rule | Source | Basis |
|---|---|---|---|
| D1 | Amounts and balances are fixed-point decimals with 2 places: S9(9)V99 (amount, category balance) and S9(10)V99 (account fields). In the files they are zoned decimal with the sign in the last byte. The ASCII samples use `{`/`A`–`I` for +0..+9 and `}`/`J`–`R` for −0..−9 (C4). | [CVTRA06Y.cpy:10](../app/cpy/CVTRA06Y.cpy#L10), [CVACT01Y.cpy:7-14](../app/cpy/CVACT01Y.cpy#L7-L14), [CVTRA01Y.cpy:9](../app/cpy/CVTRA01Y.cpy#L9) | Fact (PICs, sample bytes) |
| D2 | No statement uses `ON SIZE ERROR` or `ROUNDED` (C1). All operands have 2 decimals, so no rounding occurs. | C1 | Fact. Inference (High): no rounding is possible with these operands |
| D3 | `WS-TEMP-BAL` (S9(9)V99) receives a result computed from S9(10)V99 fields. | [L187](../app/cbl/CBTRN02C.cbl#L187), [L403-L405](../app/cbl/CBTRN02C.cbl#L403-L405) | Fact. Inference (High): above 999,999,999.99 the high-order digit is truncated without warning (IBM behaviour without `ON SIZE ERROR`) and V3 compares a wrong value |
| D4 | `TRAN-CAT-BAL` (S9(9)V99) accumulates amounts with no size check. | [L508](../app/cbl/CBTRN02C.cbl#L508), [L527](../app/cbl/CBTRN02C.cbl#L527) | Fact. Same truncation inference as D3 |
| D5 | V4 compares dates as text. That is only correct if both sides are `YYYY-MM-DD`. They are in the samples: `2022-06-10 19:27:53.000000` ([dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1)) and `2025-05-20` ([acctdata.txt:1](../app/data/ASCII/acctdata.txt#L1)). | [L414](../app/cbl/CBTRN02C.cbl#L414) | Fact for sample data. Production format: UNKNOWN |

### 3.6 Not validated (absence confirmed by search)

| Not checked | Evidence |
|---|---|
| Transaction type and category exist (TRANTYPE, TRANCATG) | Neither file is in the SELECTs ([L29-L61](../app/cbl/CBTRN02C.cbl#L29-L61)) |
| Card is active or unexpired (CARDDATA) | CARDDATA not in the SELECTs |
| Account is active | `ACCT-ACTIVE-STATUS` referenced 0 times (C3) |
| Cash credit limit | `ACCT-CASH-CREDIT-LIMIT` referenced 0 times (C3) |
| Amount is non-zero, or its sign matches the type (e.g. credits negative) | `DALYTRAN-AMT` is only added and sign-tested ([L547-L552](../app/cbl/CBTRN02C.cbl#L547-L552)) |
| Duplicate `TRAN-ID` before writing | Only the WRITE status catches it, and that abends (E4) |
| `DALYTRAN-ORIG-TS` format or future dates | Only `(1:10)` is used, in V4 |

## 4. Findings for the modernization decision

Each finding needs a decision before the rebuild: **replicate** (strict parity) or **fix** (and document the difference).

| # | Finding | Rules | Basis | Default for the Day 5–6 rebuild |
|---|---|---|---|---|
| F1 | Credits make the over-limit test stricter. Debits build up negative (P5), and V3 subtracts the debit total. So a −50.00 credit adds +50.00 to `WS-TEMP-BAL` for every later record on that account. Example: credit −50, then purchase +100 → `0 − (−50) + 100 = 150`, against a real net of 50. | V3, P5 | Arithmetic: Fact. Inference (Med): unintended; `CREDIT + DEBIT + AMT` would give the net | Replicate; flag |
| F2 | When V3 and V4 both fail, only 103 is reported; the over-limit reason is lost. | V5 | Fact | Replicate |
| F3 | Reason 109 is set but never acted on. | E5 | Fact | Replicate (no effect) |
| F4 | An abend in the TRANSACT write leaves TCATBAL and ACCOUNT updated without a transaction record. A rerun would post those amounts twice. | P7, E4 | Inference (High) | Note in scope as an operational risk |
| F5 | `WS-TEMP-BAL` is one digit smaller than its operands. | D3 | Fact (sizes) | Replicate truncation only if a test needs balances ≥ 1e9 |
| F6 | Wrong status variable in an error message. | E8 | Fact | Ignore (diagnostic only) |
| F7 | The over-limit test ignores the opening balance (`ACCT-CURR-BAL`) and account status. | V3, §3.6 | Fact | Replicate |
| F8 | I/O errors other than "key not found" on the XREF and ACCOUNT reads are not trapped. The record may post without V3/V4. | E6 | Inference (Med) | Do not replicate: rebuild fails fast on I/O errors |

## 5. Sample-data coverage

Which rules the repo's sample data actually exercises. Static checks only. Exact outcomes for V3 need a sequential trace (proposed for Day 3).

| Item | Sample data | Count | Rule exercised? |
|---|---|---|---|
| Daily records | dailytran.txt | 300 (C5) | – |
| Type 01 "Purchase" with positive amount / type 03 "Credit" with negative amount | dailytran.txt; [trantype.txt:1](../app/data/ASCII/trantype.txt#L1), [:3](../app/data/ASCII/trantype.txt#L3) | 250 / 50; no other combination (C6) | P5 both branches: yes |
| Zero amounts | dailytran.txt | 0 (C7) | P5 zero-to-credit edge: **no** |
| Cards missing from cardxref.txt | dailytran vs cardxref | 0 of 50 (C8) | V1 reject: **no** |
| Accounts missing from acctdata.txt | cardxref vs acctdata | 0 of 50 (C9) | V2 reject: **no** |
| Records with origin date after account expiry | all origin dates in 2022 (C10); earliest expiry 2023-01-06 (C11); CBTRN02C never changes expiry | 0 | V4 reject: **no** |
| Accounts that could exceed the limit | upper bound per account (C12) | 17 of 50 | V3 reject: **possible**, exact count needs Day 3 trace |
| Category keys not yet in tcatbal.txt | (account, type, category) from dailytran vs tcatbal | 50 of 100 distinct keys (C13) | P2 create and P3 update: yes, unless those records are rejected |
| Duplicate transaction IDs | dailytran.txt | 0 (C14) | E4: no |
| Starting cycle credit/debit | acctdata.txt | 0.00 on all 50 accounts (C15) | F1 only occurs after the first credit posts |

Gaps for the Day 5–6 parity tests: V1, V2, V4, the zero-amount branch, E4 and E5 have no sample records. They need small synthetic records alongside the repo data.

## 6. Open Questions

| # | Question | Evidence |
|---|---|---|
| 1 | Is F1 intended? Should the over-limit test net credits against purchases? UNKNOWN. A business owner must decide before the rebuild departs from parity. | [L403-L405](../app/cbl/CBTRN02C.cbl#L403-L405), [L548-L552](../app/cbl/CBTRN02C.cbl#L548-L552) |
| 2 | Should a record failing both V3 and V4 carry both reasons? UNKNOWN. | [L407-L420](../app/cbl/CBTRN02C.cbl#L407-L420) |
| 3 | TRANSACT is opened `OUTPUT`. Does POSTTRAN need an empty TRANSACT (e.g. after TRANBKP)? What happens if the KSDS already has records? UNKNOWN, and the scheduler order does not settle it (01-inventory Open Questions 5 and 6). | [L256](../app/cbl/CBTRN02C.cbl#L256), [TRANBKP.jcl:37-62](../app/jcl/TRANBKP.jcl#L37-L62) |
| 4 | What does production put in `DALYTRAN-ORIG-TS` and `ACCT-EXPIRAION-DATE`? V4 only works if both start with `YYYY-MM-DD`. UNKNOWN. | [L414](../app/cbl/CBTRN02C.cbl#L414) |
| 5 | Is the ASCII `dailytran.txt` the same data as EBCDIC `DALYTRAN.PS`? Inference (High) from the names; not byte-compared. | [app/data/EBCDIC](../app/data/EBCDIC) |
| 6 | What does the TRANSACT FILLER (bytes 331–350) contain after posting? UNKNOWN; parity tests should exclude it. | O3 |
| 7 | Does RC 4 (rejects present) stop the next scheduled job? UNKNOWN; not visible in the CA-7 listing. | [L229-L231](../app/cbl/CBTRN02C.cbl#L229-L231), [CardDemo.ca7:72-97](../app/scheduler/CardDemo.ca7#L72-L97) |

---

## Appendix – Count commands

Run from the repo root. Inside table cells, `\|` stands for a plain `|`. Offsets in `cut`/`substr` follow §1.2.

| ID | Command | Result |
|---|---|---|
| C1 | `for w in 'GO TO' THRU 'ALTER ' EVALUATE 'ON SIZE ERROR' ROUNDED; do grep -c -- "$w" app/cbl/CBTRN02C.cbl; done` | 0 each |
| C2 | `wc -l < app/cbl/CBTRN02C.cbl` | 731 |
| C3 | `for w in DALYTRAN-PROC-TS ACCT-ACTIVE-STATUS ACCT-CASH-CREDIT-LIMIT; do grep -c $w app/cbl/CBTRN02C.cbl; done` | 0 each |
| C4 | `cut -c143 app/data/ASCII/dailytran.txt \| sort \| uniq -c` | only `{ A–I } J–R` occur |
| C5 | `wc -l < app/data/ASCII/dailytran.txt` | 300 |
| C6 | `awk '{c=substr($0,143,1); print substr($0,17,2), (c ~ /[}J-R]/ ? "neg" : "pos")}' app/data/ASCII/dailytran.txt \| sort \| uniq -c` | 250 `01 pos`, 50 `03 neg` |
| C7 | `cut -c133-143 app/data/ASCII/dailytran.txt \| grep -c '^0000000000[{}]$'` | 0 |
| C8 | `cut -c263-278 app/data/ASCII/dailytran.txt \| sort -u \| wc -l; comm -23 <(cut -c263-278 app/data/ASCII/dailytran.txt \| sort -u) <(cut -c1-16 app/data/ASCII/cardxref.txt \| sort -u) \| wc -l` | 50 distinct cards; 0 missing |
| C9 | `cut -c26-36 app/data/ASCII/cardxref.txt \| sort -u \| wc -l; comm -23 <(cut -c26-36 app/data/ASCII/cardxref.txt \| sort -u) <(cut -c1-11 app/data/ASCII/acctdata.txt \| sort -u) \| wc -l` | 50 distinct accounts; 0 missing |
| C10 | `cut -c279-282 app/data/ASCII/dailytran.txt \| sort \| uniq -c` | 300 × `2022` |
| C11 | `cut -c59-68 app/data/ASCII/acctdata.txt \| sort \| head -1` | `2023-01-06` |
| C12 | `python3 -I assessment/scripts/overlimit_bound.py` ([script](scripts/overlimit_bound.py)) | 17 of 50 |
| C13 | `K=$(join <(awk '{print substr($0,263,16), substr($0,17,6)}' app/data/ASCII/dailytran.txt \| sort) <(awk '{print substr($0,1,16), substr($0,26,11)}' app/data/ASCII/cardxref.txt \| sort) \| awk '{print $3 $2}' \| sort -u); echo "$K" \| wc -l; comm -23 <(echo "$K") <(cut -c1-17 app/data/ASCII/tcatbal.txt \| sort -u) \| wc -l` | 100; 50 |
| C14 | `cut -c1-16 app/data/ASCII/dailytran.txt \| sort \| uniq -d \| wc -l` | 0 |
| C15 | `cut -c79-102 app/data/ASCII/acctdata.txt \| sort \| uniq -c` | 50 × `00000000000{00000000000{` |
| C16 | `grep -c REDEFINES app/cbl/CBTRN02C.cbl` | 2 |
| C17 | `grep -cE '^ {7} *88 ' app/cbl/CBTRN02C.cbl` | 2 |
| C18 | `sed -n '425,436p' app/cbl/CBTRN02C.cbl \| grep -c 'MOVE '` | 12 |
| C19 | `grep -cE 'OPEN +(INPUT\|OUTPUT\|I-O\|EXTEND)' app/cbl/CBTRN02C.cbl` | 6 |
