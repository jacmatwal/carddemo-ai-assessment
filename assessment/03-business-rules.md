# 03 – Business Rules: CBTRN02C, Daily Transaction Posting (Day 2)

Program: [CBTRN02C.cbl](../app/cbl/CBTRN02C.cbl) (731 lines), run by job POSTTRAN ([POSTTRAN.jcl:23](../app/jcl/POSTTRAN.jcl#L23)). It reads the daily transaction file. Each record is either rejected with a reason code or posted to three VSAM files.
Rules are numbered by type: **V** validation, **P** posting/calculation, **E** error handling/control, **O** output, **D** data types. One row per rule, with a sample-data test case for the Day 5 parity tests. Facts cite code. Inferences are labelled. Numbers come from the [Appendix](#appendix--count-commands).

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
| `XREF-CARD-NUM` | X(16) | 1–16 | CARDXREF key | [CVACT03Y.cpy:5](../app/cpy/CVACT03Y.cpy#L5) |
| `ACCT-ID` | 9(11) | 1–11 | ACCTDATA key | [CVACT01Y.cpy:5](../app/cpy/CVACT01Y.cpy#L5) |
| `ACCT-ACTIVE-STATUS` | X(1) | 12 | **not referenced** (C3) | [CVACT01Y.cpy:6](../app/cpy/CVACT01Y.cpy#L6) |
| `TRANCAT-ACCT-ID` / `TRANCAT-TYPE-CD` / `TRANCAT-CD` | 9(11) / X(2) / 9(4) | 1–17 | TCATBAL key (`TRAN-CAT-KEY`) | [CVTRA01Y.cpy:5-8](../app/cpy/CVTRA01Y.cpy#L5-L8) |
| TCATBAL `FILLER` | X(22) | 29–50 | not set when a record is created (P2) | [CVTRA01Y.cpy:10](../app/cpy/CVTRA01Y.cpy#L10) |
| `TRAN-PROC-TS` | X(26) | 305–330 | set from the clock (P6) | [CVTRA05Y.cpy:17](../app/cpy/CVTRA05Y.cpy#L17) |
| TRANSACT `FILLER` | X(20) | 331–350 | never set (O3) | [CVTRA05Y.cpy:18](../app/cpy/CVTRA05Y.cpy#L18) |
| `FD-TRANS-ID`, `FD-XREF-CARD-NUM`, `FD-ACCT-ID`, `FD-TRAN-CAT-KEY` | X(16), X(16), 9(11), 17 bytes | 1–16, 1–16, 1–11, 1–17 | record keys in the FDs | [CBTRN02C.cbl:73](../app/cbl/CBTRN02C.cbl#L73), [:78](../app/cbl/CBTRN02C.cbl#L78), [:88](../app/cbl/CBTRN02C.cbl#L88), [:93-96](../app/cbl/CBTRN02C.cbl#L93-L96) |
| `REJECT-TRAN-DATA` / `VALIDATION-TRAILER` | X(350) / X(80) | 1–350 / 351–430 | reject record | [CBTRN02C.cbl:176-178](../app/cbl/CBTRN02C.cbl#L176-L178) |
| `WS-VALIDATION-FAIL-REASON` / `-DESC` | 9(4) / X(76) | WS | reason code and text | [CBTRN02C.cbl:181-182](../app/cbl/CBTRN02C.cbl#L181-L182) |
| `WS-TRANSACTION-COUNT` / `WS-REJECT-COUNT` | 9(9) each | WS | run counters | [CBTRN02C.cbl:185-186](../app/cbl/CBTRN02C.cbl#L185-L186) |
| `WS-CREATE-TRANCAT-REC` | X(1) | WS | create-or-update flag for TCATBAL | [CBTRN02C.cbl:190](../app/cbl/CBTRN02C.cbl#L190) |
| `DB2-FORMAT-TS` | X(26) | WS | clock timestamp for `TRAN-PROC-TS` | [CBTRN02C.cbl:159](../app/cbl/CBTRN02C.cbl#L159) |
| `APPL-RESULT` | S9(9) COMP | WS | internal status; 88 `APPL-AOK` = 0, `APPL-EOF` = 16 | [CBTRN02C.cbl:142-144](../app/cbl/CBTRN02C.cbl#L142-L144) |
| `ABCODE` | S9(9) BINARY | WS | abend code | [CBTRN02C.cbl:147](../app/cbl/CBTRN02C.cbl#L147) |
| File status fields (`DALYTRAN-STATUS` … `TCATBALF-STATUS`) | 2 × X(1) each | WS | FILE STATUS targets | [CBTRN02C.cbl:103-129](../app/cbl/CBTRN02C.cbl#L103-L129) |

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

One row per rule. `Lnnn` links point to CBTRN02C.cbl. Column notes:

- **Fields (PIC)**: the source for every PIC is in §1.2.
- **Confidence**: `Fact` = read directly from the cited lines. `Inference (High/Med/Low)` = derived; the reason is in the cell.
- **Sample-data test case**: a record in `app/data/ASCII` that exercises the rule, with the expected result. Expected results come from the trace script (C20). They are confirmed by running the unmodified CBTRN02C under GnuCOBOL ([03b-oracle-comparison.md](03b-oracle-comparison.md)), except four internal values the program does not output (V3 equal-to-limit, V7's 1,519.87, D2's 2,468.09, D3's maximum; [03b §5](03b-oracle-comparison.md#5-new-facts-and-what-changes-in-03)). Those remain Inference (High) from the trace. Other values: `None in sample (Cn)` = a count shows no record exercises this case, so a synthetic record is needed. `Fault injection` = only an I/O error can trigger it, not a data record. `UNKNOWN` = not determined.

### 3.1 Validation (reject reasons)

| Rule ID | Plain-English rule | Source | Fields involved (PIC) | Conditions and edge cases | Confidence | Sample-data test case |
|---|---|---|---|---|---|---|
| V1 | The card number on the daily record must exist in the card cross-reference file. If not, reject with reason **100** "INVALID CARD NUMBER FOUND". | [L380-L392](../app/cbl/CBTRN02C.cbl#L380-L392) | `DALYTRAN-CARD-NUM` X(16) → `FD-XREF-CARD-NUM` X(16); `WS-VALIDATION-FAIL-REASON` 9(4) | Exact 16-byte key match. Only `INVALID KEY` is tested (E6). | Fact | Pass: [dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1), card `4859452612877065` → [cardxref.txt:21](../app/data/ASCII/cardxref.txt#L21), account 7. Reject: None in sample (C8). |
| V2 | The account on the cross-reference record must exist in the account file. If not, reject with reason **101** "ACCOUNT RECORD NOT FOUND". | [L371-L376](../app/cbl/CBTRN02C.cbl#L371-L376), [L393-L399](../app/cbl/CBTRN02C.cbl#L393-L399) | `XREF-ACCT-ID` 9(11) → `FD-ACCT-ID` 9(11) | Checked only if V1 passed. When V1 fails, V2–V4 are skipped. | Fact | Pass: [dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1) → account 7 at [acctdata.txt:7](../app/data/ASCII/acctdata.txt#L7). Reject: None in sample (C9). |
| V3 | Over-limit test: cycle credit − cycle debit + amount must not exceed the credit limit. If it does, reject with reason **102** "OVERLIMIT TRANSACTION". | [L403-L413](../app/cbl/CBTRN02C.cbl#L403-L413) | `ACCT-CURR-CYC-CREDIT`, `ACCT-CURR-CYC-DEBIT`, `ACCT-CREDIT-LIMIT` S9(10)V99; `DALYTRAN-AMT` S9(9)V99; `WS-TEMP-BAL` S9(9)V99 | Equal to the limit passes. `ACCT-CURR-BAL` is not used (F7). Debits are stored negative (P5), so earlier credits raise the result (F1). Credits are tested too: a credit fails when credit − debit already exceeds limit + \|amount\|. Results above 999,999,999.99 do not fit `WS-TEMP-BAL` (D3). | Fact. Inference (High): a credit can fail (from the arithmetic). Inference (High): oversized results are truncated, as IBM documents when there is no `ON SIZE ERROR` ([03b §6.6](03b-oracle-comparison.md#66-what-ibm-documents) I2–I4) (D3) | Reject, first record on its account: [dailytran.txt:16](../app/data/ASCII/dailytran.txt#L16), account 37 ([acctdata.txt:37](../app/data/ASCII/acctdata.txt#L37)): 0 − 0 + 715.44 > 446.00 → 102. Pass: [dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1): 504.77 ≤ 2,065.00. F1 case: [dailytran.txt:155](../app/data/ASCII/dailytran.txt#L155) → 102 (see F1). Equal to limit: None in sample (C20 prints 0). Credit rejected: None in sample (C20 prints 0). |
| V4 | Expiry test: the account expiry date must be on or after the date part of the transaction's origin timestamp. If not, reject with reason **103** "TRANSACTION RECEIVED AFTER ACCT EXPIRATION". | [L414-L420](../app/cbl/CBTRN02C.cbl#L414-L420) | `ACCT-EXPIRAION-DATE` X(10); `DALYTRAN-ORIG-TS` X(26), bytes 1–10 | Text comparison, not a date comparison (D5). The expiry day itself passes. A blank expiry fails. | Fact. Blank expiry: Inference (High): space sorts before digits in ASCII and EBCDIC | Pass: [dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1) `2022-06-10` vs `2024-12-13` at [acctdata.txt:7](../app/data/ASCII/acctdata.txt#L7). Reject: None in sample (C10, C11). |
| V5 | V3 and V4 are both evaluated. If both fail, 103 overwrites 102 and only 103 is reported. | [L407-L420](../app/cbl/CBTRN02C.cbl#L407-L420) | `WS-VALIDATION-FAIL-REASON` 9(4); `WS-VALIDATION-FAIL-REASON-DESC` X(76) | The order of the two `IF`s decides which reason survives. | Fact | None in sample: V4 never fails (C10, C11). |
| V6 | Before each record the reason is set to 0 and the description to spaces. After validation, a non-zero reason means: write a reject record, add 1 to the reject count, change no master file. Reason 0 means: post (P1–P7). | [L208-L216](../app/cbl/CBTRN02C.cbl#L208-L216) | `WS-VALIDATION-FAIL-REASON` 9(4); `WS-VALIDATION-FAIL-REASON-DESC` X(76); `WS-REJECT-COUNT` 9(9) | A rejected record never touches TCATBAL, ACCOUNT or TRANSACT, so it does not change V3 for later records. | Fact | [dailytran.txt:16](../app/data/ASCII/dailytran.txt#L16) → 102; the next record, [dailytran.txt:17](../app/data/ASCII/dailytran.txt#L17), posts (C20). |
| V7 | Each record re-reads its account, and each posting rewrites it, so V3 sees every earlier posting to the same account in this run. Record order changes results. | [L395](../app/cbl/CBTRN02C.cbl#L395), [L554](../app/cbl/CBTRN02C.cbl#L554) | `ACCT-CURR-CYC-CREDIT`, `ACCT-CURR-CYC-DEBIT` S9(10)V99 | DALYTRAN is sequential, so file order is processing order. | Fact | [dailytran.txt:50](../app/data/ASCII/dailytran.txt#L50), account 26: 907.55 alone is under the 2,181.00 limit, but after lines 4, 8 and 45 post: 1,519.87 + 907.55 = 2,427.42 → 102 (C20). |

### 3.2 Posting and calculation (valid records only)

| Rule ID | Plain-English rule | Source | Fields involved (PIC) | Conditions and edge cases | Confidence | Sample-data test case |
|---|---|---|---|---|---|---|
| P1 | The category-balance key is (account from the cross-reference, transaction type, category code). The daily record has no account field. | [L469-L471](../app/cbl/CBTRN02C.cbl#L469-L471) | `XREF-ACCT-ID` 9(11), `DALYTRAN-TYPE-CD` X(2), `DALYTRAN-CAT-CD` 9(4) → `FD-TRAN-CAT-KEY` (17 bytes) | Type and category are not validated (§3.6), so any value that passes V1–V4 gets a key. | Fact | [dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1) → key `00000000007` `01` `0001`, present at [tcatbal.txt:7](../app/data/ASCII/tcatbal.txt#L7). |
| P2 | No category-balance record for the key (status 23): create one with balance = amount. | [L474-L479](../app/cbl/CBTRN02C.cbl#L474-L479), [L495-L510](../app/cbl/CBTRN02C.cbl#L495-L510) | `TRAN-CAT-BAL` S9(9)V99; `WS-CREATE-TRANCAT-REC` X(1); TCATBAL FILLER X(22) | `INITIALIZE` clears the named fields first. It does not touch the FILLER (no `WITH FILLER`), so the new record's bytes 29–50 keep leftover content. Compare key and balance only. | Fact. FILLER: Inference (High) on the production compiler: IBM documents that `INITIALIZE` without `WITH FILLER` skips FILLER items and that `READ ... INTO` moves nothing when the read fails ([03b §6.6](03b-oracle-comparison.md#66-what-ibm-documents) I7, I8). Confirmed on GnuCOBOL: 22 zeros left over from earlier reads, starting with line 1 ([03b](03b-oracle-comparison.md) N1), and a marker carried over under four compiler settings ([03b §6.4](03b-oracle-comparison.md#64-synthetic-records)). A record created before the first successful TCATBAL read gets the initial WORKING-STORAGE content instead, which IBM leaves undefined ([03b §6.6](03b-oracle-comparison.md#66-what-ibm-documents) I9): under GnuCOBOL spaces, or X'00' with `-fdefaultbyte=0`. **compiler-dependent: confirm on the production compiler** | [dailytran.txt:2](../app/data/ASCII/dailytran.txt#L2): account 20, type 03, category 0001, key not in tcatbal.txt → created with −919.00 (C20). |
| P3 | Category-balance record exists: add the amount to its balance and rewrite it. | [L526-L528](../app/cbl/CBTRN02C.cbl#L526-L528) | `TRAN-CAT-BAL` S9(9)V99 | Also applies to a record created earlier in the same run. | Fact | [dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1) → [tcatbal.txt:7](../app/data/ASCII/tcatbal.txt#L7): 0.00 + 504.77 = 504.77. Update of a record created this run: None in sample: each new key occurs once (C20). |
| P4 | Add the amount to the account's current balance, whatever its sign. | [L547](../app/cbl/CBTRN02C.cbl#L547) | `ACCT-CURR-BAL` S9(10)V99; `DALYTRAN-AMT` S9(9)V99 | Not used by V3 (F7). | Fact | [dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1) → account 7 ([acctdata.txt:7](../app/data/ASCII/acctdata.txt#L7)): 193.00 + 504.77 = 697.77. |
| P5 | Amount ≥ 0 is added to cycle credit; amount < 0 is added to cycle debit. | [L548-L552](../app/cbl/CBTRN02C.cbl#L548-L552) | `ACCT-CURR-CYC-CREDIT`, `ACCT-CURR-CYC-DEBIT` S9(10)V99 | The debit total builds up as a negative number. Zero goes to credit. | Fact | ≥ 0: [dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1), +504.77 → credit. < 0: [dailytran.txt:2](../app/data/ASCII/dailytran.txt#L2), −919.00 → debit. Zero: None in sample (C7). |
| P6 | Copy 12 fields (C18) from the daily record to the transaction record, set the processed timestamp from the system clock, and write it to TRANSACT. | [L425-L438](../app/cbl/CBTRN02C.cbl#L425-L438), [L692-L705](../app/cbl/CBTRN02C.cbl#L692-L705), [L564](../app/cbl/CBTRN02C.cbl#L564) | `TRAN-RECORD` 350 bytes; `TRAN-PROC-TS` X(26); `DB2-FORMAT-TS` X(26) | Source and target fields have the same PICs (CVTRA05Y and CVTRA06Y share the layout up to byte 304). Alphanumeric fields copy byte for byte. Numeric fields (`TRAN-CAT-CD` 9(4), `TRAN-AMT` S9(9)V99, `TRAN-MERCHANT-ID` 9(9), [L427](../app/cbl/CBTRN02C.cbl#L427), [L430-L431](../app/cbl/CBTRN02C.cbl#L430-L431)) are numeric MOVEs. Input `DALYTRAN-PROC-TS` is ignored. Format `YYYY-MM-DD-HH.MM.SS.hh0000` differs from the sample `ORIG-TS` (`2022-06-10 19:27:53.000000`). FILLER never set (O3). | Fact. Inference (High): `hh` = hundredths of a second (standard `CURRENT-DATE` layout). Inference (Med): a numeric MOVE can normalize the sign nibble (compiler-option dependent), so numeric fields may not be byte-identical. Shown under GnuCOBOL: an amount ending in a plain digit (`00000001234`) is written with a sign (`0000000123D`) ([output](oracle/out/cases/rules/transact.txt)) | [dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1) → TRANSACT alphanumeric fields equal the input bytes; numeric fields equal by value. Exclude bytes 305–350 (clock, FILLER). |
| P7 | For each posted record: update the category balance, then the account, then write TRANSACT. | [L440-L442](../app/cbl/CBTRN02C.cbl#L440-L442) | – | The order only shows when a later step fails (E4, F4). | Fact | Fault injection. |
| P8 | CBTRN02C never resets the cycle totals; the interest job CBACT04C zeroes them in `1050-UPDATE-ACCOUNT`, which it performs when the account number changes, except for the last account (F9). | [L403-L404](../app/cbl/CBTRN02C.cbl#L403-L404), [L549-L551](../app/cbl/CBTRN02C.cbl#L549-L551) (only uses, C22); [CBACT04C.cbl:350-354](../app/cbl/CBACT04C.cbl#L350-L354), [:188-221](../app/cbl/CBACT04C.cbl#L188-L221) | `ACCT-CURR-CYC-CREDIT`, `ACCT-CURR-CYC-DEBIT` S9(10)V99 | 1050 runs only when `TRANCAT-ACCT-ID` changes ([CBACT04C.cbl:194-196](../app/cbl/CBACT04C.cbl#L194-L196)). The end-of-file call at [:219-220](../app/cbl/CBACT04C.cbl#L219-L220) is unreachable: it is the `ELSE` of `IF END-OF-FILE = 'N'` (L189) inside `PERFORM UNTIL END-OF-FILE = 'Y'` (L188), and `END-OF-FILE` becomes `'Y'` only at L340 (C25). So for every account except the last in TCATBAL key order, V3 measures activity since the last CBACT04C run; the last account's totals carry over. | Fact (control flow, C25). Inference (Med): "cycle" = interest period, from the field names | Not testable in CBTRN02C alone. The sample starts with all cycle totals at 0.00 (C15). |

### 3.3 Error handling and job control

| Rule ID | Plain-English rule | Source | Fields involved (PIC) | Conditions and edge cases | Confidence | Sample-data test case |
|---|---|---|---|---|---|---|
| E1 | Any OPEN or CLOSE that does not return status `00` stops the job with abend code 999. | e.g. [L236-L252](../app/cbl/CBTRN02C.cbl#L236-L252), [L707-L711](../app/cbl/CBTRN02C.cbl#L707-L711) | File status groups 2 × X(1); `ABCODE` S9(9) BINARY | Abend through `CALL 'CEE3ABD'`, timing 0. All 6 OPENs (C19) and 6 CLOSEs (C23) follow this pattern. | Fact | Fault injection. |
| E2 | DALYTRAN read: status `00` = process, `10` = end of file, anything else = abend. | [L345-L369](../app/cbl/CBTRN02C.cbl#L345-L369) | `DALYTRAN-STATUS` 2 × X(1); `APPL-RESULT` S9(9) COMP | End of file sets `END-OF-FILE` and the loop ends. | Fact | End of file after [dailytran.txt:300](../app/data/ASCII/dailytran.txt#L300) (C5). Other status: Fault injection. |
| E3 | Category-balance READ: `00` or `23` continue, anything else = abend. WRITE or REWRITE not `00` = abend. | [L481-L493](../app/cbl/CBTRN02C.cbl#L481-L493), [L512-L524](../app/cbl/CBTRN02C.cbl#L512-L524), [L530-L542](../app/cbl/CBTRN02C.cbl#L530-L542) | `TCATBALF-STATUS` 2 × X(1) | `23` routes to P2. | Fact | `00`: [dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1). `23`: [dailytran.txt:2](../app/data/ASCII/dailytran.txt#L2). Other: Fault injection. |
| E4 | TRANSACT WRITE not `00` = abend. By then the category balance and account are already updated for that record (P7). | [L562-L578](../app/cbl/CBTRN02C.cbl#L562-L578) | `TRANFILE-STATUS` 2 × X(1) | A duplicate `TRAN-ID` triggers it. | Fact. Inference (High): batch VSAM has no rollback, so those two updates stay. Shown under GnuCOBOL (F4) | Duplicate `TRAN-ID`: None in sample (C14). |
| E5 | Account REWRITE `INVALID KEY` sets reason **109**, which nothing reads. | [L554-L559](../app/cbl/CBTRN02C.cbl#L554-L559), [L440-L442](../app/cbl/CBTRN02C.cbl#L440-L442) | `WS-VALIDATION-FAIL-REASON` 9(4) | The transaction is still written and not counted as a reject; V6 resets the reason for the next record. ACCTFILE status is not checked after the REWRITE. | Fact. Inference (High): unreachable in practice, because V2 read the same key moments earlier | Fault injection. |
| E6 | XREF and ACCOUNT reads test only `INVALID KEY`, not FILE STATUS. V3 and V4 sit inside the ACCOUNT read's `NOT INVALID KEY` branch. | [L383-L391](../app/cbl/CBTRN02C.cbl#L383-L391), [L395-L421](../app/cbl/CBTRN02C.cbl#L395-L421) | `XREFFILE-STATUS`, `ACCTFILE-STATUS` 2 × X(1) | On an I/O error that is not an invalid-key condition, neither branch runs. | Fact. Inference (Med): the reason stays 0, V3/V4 are skipped, and the record posts with data left from the previous record (F8) | Fault injection. |
| E7 | `RETURN-CODE` is set to 4 if at least one record was rejected. | [L229-L231](../app/cbl/CBTRN02C.cbl#L229-L231) | `WS-REJECT-COUNT` 9(9); `RETURN-CODE` (special register, no PIC in source) | Otherwise the program does not set it. | Fact. Inference (High): otherwise 0 | Full sample run → RC 4 (38 rejects, C20). |
| E8 | The error path of the DALYREJS close displays `XREFFILE-STATUS`, not `DALYREJS-STATUS`. | [L637-L653](../app/cbl/CBTRN02C.cbl#L637-L653) | `XREFFILE-STATUS`, `DALYREJS-STATUS` 2 × X(1) | Diagnostic text only; the abend still happens. | Fact | Fault injection. |
| E9 | The "processed" count includes rejected records. Both counts are displayed at the end. | [L206](../app/cbl/CBTRN02C.cbl#L206), [L214](../app/cbl/CBTRN02C.cbl#L214), [L227-L228](../app/cbl/CBTRN02C.cbl#L227-L228) | `WS-TRANSACTION-COUNT`, `WS-REJECT-COUNT` 9(9) | – | Fact | Full sample run → processed 300, rejected 38 (C5, C20). |
| E10 | Reject-file WRITE not `00` = abend. | [L446-L465](../app/cbl/CBTRN02C.cbl#L446-L465) | `DALYREJS-STATUS` 2 × X(1) | – | Fact | Fault injection. |

### 3.4 Output layout

| Rule ID | Plain-English rule | Source | Fields involved (PIC) | Conditions and edge cases | Confidence | Sample-data test case |
|---|---|---|---|---|---|---|
| O1 | Reject record (430 bytes) = the 350-byte daily record unchanged + 4-digit reason + 76-character description. | [L176-L182](../app/cbl/CBTRN02C.cbl#L176-L182), [L446-L451](../app/cbl/CBTRN02C.cbl#L446-L451), [POSTTRAN.jcl:36](../app/jcl/POSTTRAN.jcl#L36) | `REJECT-TRAN-DATA` X(350); `VALIDATION-TRAILER` X(80) = reason 9(4) + description X(76) | The JCL agrees: `LRECL=430`. | Fact | [dailytran.txt:16](../app/data/ASCII/dailytran.txt#L16) → its 350 bytes + `0102` + `OVERLIMIT TRANSACTION` padded with spaces to 76 (C20). |
| O2 | TRANSACT is opened `OUTPUT`, not `I-O` or `EXTEND`. | [L256](../app/cbl/CBTRN02C.cbl#L256) | – | Effect on a non-empty KSDS: UNKNOWN (Open Question 3). | Fact | UNKNOWN: depends on TRANSACT's state before the run. |
| O3 | `TRAN-RECORD` is never `INITIALIZE`d or moved as a whole, so its 20-byte FILLER keeps whatever was in WORKING-STORAGE. | [CVTRA05Y.cpy:18](../app/cpy/CVTRA05Y.cpy#L18), [L425-L438](../app/cbl/CBTRN02C.cbl#L425-L438) | TRANSACT FILLER X(20) | Content depends on compiler options. | Fact. Content: UNKNOWN on z/OS, where IBM leaves it undefined ([03b §6.6](03b-oracle-comparison.md#66-what-ibm-documents) I9); under GnuCOBOL 20 spaces ([03b](03b-oracle-comparison.md) N2), or X'00' with `-fdefaultbyte=0` ([03b §6.4](03b-oracle-comparison.md#64-synthetic-records)). **compiler-dependent: confirm on the production compiler** | Exclude bytes 331–350 from comparison (Open Question 6). |
| O4 | SYSOUT: a start line, one line per category-balance record created, the two counts, and an end line. Before each abend: an error line, the file status, and `ABENDING PROGRAM`. | [L194](../app/cbl/CBTRN02C.cbl#L194), [L476-L477](../app/cbl/CBTRN02C.cbl#L476-L477), [L227-L228](../app/cbl/CBTRN02C.cbl#L227-L228), [L232](../app/cbl/CBTRN02C.cbl#L232), [L707-L711](../app/cbl/CBTRN02C.cbl#L707-L711), [L714-L727](../app/cbl/CBTRN02C.cbl#L714-L727) | `FD-TRAN-CAT-KEY` (17 bytes); `WS-TRANSACTION-COUNT`, `WS-REJECT-COUNT` 9(9) | The counts print as 9 digits with leading zeros. Matters only if SYSOUT is part of parity. | Fact | Full sample run → 50 `TCATBAL record not found for key : … Creating.` lines, the first for key `00000000020030001` ([dailytran.txt:2](../app/data/ASCII/dailytran.txt#L2)); `TRANSACTIONS PROCESSED :000000300`; `TRANSACTIONS REJECTED  :000000038` (C20). |

### 3.5 Data types a rebuild must match

| Rule ID | Plain-English rule | Source | Fields involved (PIC) | Conditions and edge cases | Confidence | Sample-data test case |
|---|---|---|---|---|---|---|
| D1 | Amounts and balances are fixed-point decimals with 2 places, stored as zoned decimal with the sign in the last byte. | [CVTRA06Y.cpy:10](../app/cpy/CVTRA06Y.cpy#L10), [CVACT01Y.cpy:7-14](../app/cpy/CVACT01Y.cpy#L7-L14), [CVTRA01Y.cpy:9](../app/cpy/CVTRA01Y.cpy#L9) | S9(9)V99 (amount, category balance); S9(10)V99 (account fields) | The ASCII samples use `{`/`A`–`I` for +0..+9 and `}`/`J`–`R` for −0..−9 in the last byte (C4). | Fact | [dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1) `0000005047G` = +504.77; [dailytran.txt:2](../app/data/ASCII/dailytran.txt#L2) `0000009190}` = −919.00. |
| D2 | No statement uses `ON SIZE ERROR` or `ROUNDED` (C1). All operands have 2 decimals, so results are exact to the cent. | C1 | all amount fields above | Use decimal, not binary floating point, in the rebuild. | Fact. Inference (High): no rounding is possible with these operands | [dailytran.txt:155](../app/data/ASCII/dailytran.txt#L155): `WS-TEMP-BAL` = 2,468.09 exactly (C20). |
| D3 | `WS-TEMP-BAL` (S9(9)V99) receives a result computed from S9(10)V99 fields. | [L187](../app/cbl/CBTRN02C.cbl#L187), [L403-L405](../app/cbl/CBTRN02C.cbl#L403-L405) | `WS-TEMP-BAL` S9(9)V99; account fields S9(10)V99 | The result can have 11 integer digits (operands up to 9,999,999,999.99 with opposite signs); `WS-TEMP-BAL` holds 9. Above 999,999,999.99 up to two high-order digits are lost and V3 compares a wrong value. | Fact (sizes). Inference (High): silent high-order truncation without `ON SIZE ERROR` on the production compiler, as IBM documents ([03b §6.6](03b-oracle-comparison.md#66-what-ibm-documents) I1–I4). Inference (Med): not compiler-dependent; in the pages read, IBM ties a truncation option (TRUNC) only to binary fields, and these are DISPLAY (I5). Not run on z/OS. Shown on GnuCOBOL under four settings: V3 compares the truncated value, so some over-limit transactions post ([03b §6.4](03b-oracle-comparison.md#64-synthetic-records)) | None in sample: max \|`WS-TEMP-BAL`\| is 4,440.42 (C20). Synthetic: cases D3a and D3b ([03b §6.4](03b-oracle-comparison.md#64-synthetic-records)). |
| D4 | Running balances accumulate with no size check: `TRAN-CAT-BAL` and the three account fields. | [L508](../app/cbl/CBTRN02C.cbl#L508), [L527](../app/cbl/CBTRN02C.cbl#L527), [L547-L551](../app/cbl/CBTRN02C.cbl#L547-L551) | `TRAN-CAT-BAL` S9(9)V99; `ACCT-CURR-BAL`, `ACCT-CURR-CYC-CREDIT`, `ACCT-CURR-CYC-DEBIT` S9(10)V99 | Same truncation as D3, above 999,999,999.99 (category) or 9,999,999,999.99 (account). | Fact. Inference (High): values truncate as in D3. Shown on GnuCOBOL under four settings. Sign: under GnuCOBOL a negative result truncated to zero keeps its negative sign ([03b](03b-oracle-comparison.md) N4). IBM documents a positive sign (X'C') for zero results of arithmetic statements and does not address truncated results ([03b §6.6](03b-oracle-comparison.md#66-what-ibm-documents) I6). Inference (Med): z/OS writes +0. **compiler-dependent: confirm on the production compiler** | None in sample: max \|`TRAN-CAT-BAL`\| 4,081.98, max \|`ACCT-CURR-BAL`\| 4,212.54 (C20). Synthetic: cases D4-bal, D4-cc, D4-cd ([03b §6.4](03b-oracle-comparison.md#64-synthetic-records)). |
| D5 | V4 compares dates as text. That is only correct if both sides start with `YYYY-MM-DD`. | [L414](../app/cbl/CBTRN02C.cbl#L414) | `ACCT-EXPIRAION-DATE` X(10); `DALYTRAN-ORIG-TS` X(26) | Production format: UNKNOWN (Open Question 4). | Fact for sample data | [dailytran.txt:1](../app/data/ASCII/dailytran.txt#L1) `2022-06-10 19:27:53.000000` vs [acctdata.txt:7](../app/data/ASCII/acctdata.txt#L7) `2024-12-13`. |

### 3.6 Not validated (absence confirmed by search)

| Not checked | Evidence |
|---|---|
| Transaction type and category exist (TRANTYPE, TRANCATG) | Neither file is in the SELECTs ([L29-L61](../app/cbl/CBTRN02C.cbl#L29-L61)) |
| Card is active or unexpired (CARDDATA) | CARDDATA not in the SELECTs |
| Account is active | `ACCT-ACTIVE-STATUS` referenced 0 times (C3) |
| Cash credit limit | `ACCT-CASH-CREDIT-LIMIT` referenced 0 times (C3) |
| Amount is non-zero, or its sign matches the type (e.g. credits negative) | `DALYTRAN-AMT` is only added and sign-tested ([L547-L552](../app/cbl/CBTRN02C.cbl#L547-L552)) |
| Duplicate `TRAN-ID` before writing | Only the WRITE status catches it, and that abends (E4) |
| Numeric input fields hold valid digits (`DALYTRAN-AMT`, `DALYTRAN-CAT-CD`) | The only `NUMERIC` test is on a file status ([L715](../app/cbl/CBTRN02C.cbl#L715), C24). Inference (Low): invalid zoned data in `DALYTRAN-AMT` causes a data-exception abend at [L403-L405](../app/cbl/CBTRN02C.cbl#L403-L405), not the 999 path. IBM leaves the result undefined. The NUMCHECK compiler option decides whether the data is checked (default: no check) and whether a failed check warns or abends; the INVDATA option also tells the compiler how to treat invalid DISPLAY data ([03b §6.6](03b-oracle-comparison.md#66-what-ibm-documents) I10, I11). **compiler-dependent: confirm on the production compiler** |
| `DALYTRAN-ORIG-TS` format or future dates | Only `(1:10)` is used, in V4 |

## 4. Findings for the modernization decision

Each finding needs a decision before the rebuild: **replicate** (strict parity) or **fix** (and document the difference).

| # | Finding | Rules | Basis | Default for the Day 5–6 rebuild |
|---|---|---|---|---|
| F1 | Credits make the over-limit test stricter. Debits build up negative (P5), and V3 subtracts the debit total. So a −50.00 credit adds +50.00 to `WS-TEMP-BAL` for every later record on that account. Sample case: [dailytran.txt:155](../app/data/ASCII/dailytran.txt#L155), account 7, purchase 955.11. Earlier posts: +504.77 (line 1), +428.33 (line 114) and a −579.88 credit (line 154). Coded: 933.10 − (−579.88) + 955.11 = 2,468.09 > 2,065.00 → 102. Without the line 154 credit it would pass (1,888.21). With a net formula it would pass (1,308.33). In the sample, 20 of 38 rejects pass the net formula given the same prior state (C20). Over a whole run with the fix, rejects fall from 38 to 23: 17 more post and 2 that posted are rejected ([rebuild](rebuild/README.md#what-fixing-f1-would-change)). | V3, P5 | Arithmetic: Fact. Sample case: confirmed by the oracle ([03b §3](03b-oracle-comparison.md#3-f1-confirmed)). Inference (Med): unintended; `CREDIT + DEBIT + AMT` would give the net | Replicate; flag |
| F2 | When V3 and V4 both fail, only 103 is reported; the over-limit reason is lost. | V5 | Fact | Replicate |
| F3 | Reason 109 is set but never acted on. | E5 | Fact | Do not replicate: stop the run if the account update fails ([05b §5](05b-build-spec-cbtrn02c.md#5-decisions-before-build)) |
| F4 | An abend in the TRANSACT write leaves TCATBAL and ACCOUNT updated without a transaction record. A rerun would post those amounts twice. | P7, E4 | Confirmed under GnuCOBOL with a duplicate `TRAN-ID`: the stopped run left three accounts updated with no record for the third, and a corrected rerun, started without a TRANSACT file, posted all three amounts twice ([stopped](oracle/out/cases/duplicate/acctdata.txt), [rerun](oracle/out/cases/rerun/acctdata.txt)). Inference (High): the same on z/OS | Do not replicate: save nothing from a stopped run ([05b §5](05b-build-spec-cbtrn02c.md#5-decisions-before-build)) |
| F5 | `WS-TEMP-BAL` is one digit smaller than its operands. | D3 | Fact (sizes) | Replicate truncation only if a test needs balances ≥ 1e9 |
| F6 | Wrong status variable in an error message. | E8 | Fact | Ignore (diagnostic only) |
| F7 | The over-limit test ignores the opening balance (`ACCT-CURR-BAL`) and account status. | V3, §3.6 | Fact | Replicate |
| F8 | I/O errors other than "key not found" on the XREF and ACCOUNT reads are not trapped. The record may post without V3/V4. | E6 | Inference (Med) | Do not replicate: rebuild fails fast on I/O errors. Refined in [05b §5](05b-build-spec-cbtrn02c.md#5-decisions-before-build): retry once on a transient status, then stop |
| F9 | Outside CBTRN02C: CBACT04C never performs `1050-UPDATE-ACCOUNT` for the last account in TCATBAL key order, so that account gets no interest added to its balance ([CBACT04C.cbl:352](../app/cbl/CBACT04C.cbl#L352)) and no cycle reset. | P8 | Fact (C25); confirmed by the oracle ([03b §4](03b-oracle-comparison.md#4-f9-confirmed)) | Out of scope for the CBTRN02C rebuild; flag for the Day 4 scope |

**Upstream reports.** Jacob Walker checked the upstream repository on 2026-12-20 and confirmed the matches for F1, F3, F6 and F9 ([human-review-log.md](human-review-log.md)); neither report was consulted during the assessment, and the agent has not read them.

- F1: Also reported upstream in [PR #32](https://github.com/aws-samples/aws-mainframe-modernization-carddemo/pull/32); found independently here and confirmed with the oracle ([03b §3](03b-oracle-comparison.md#3-f1-confirmed)).
- F3: Also reported upstream in [PR #32](https://github.com/aws-samples/aws-mainframe-modernization-carddemo/pull/32); found independently here from the code. Fault-only path (E5 test case: fault injection), so the oracle runs on sample data cannot test it.
- F6: Also reported upstream in [PR #32](https://github.com/aws-samples/aws-mainframe-modernization-carddemo/pull/32); found independently here from the code. Fault-only path (E8 test case: fault injection), so the oracle runs on sample data cannot test it.
- F9: Also reported upstream in [issue #64](https://github.com/aws-samples/aws-mainframe-modernization-carddemo/issues/64); found independently here and confirmed with the oracle ([03b §4](03b-oracle-comparison.md#4-f9-confirmed)).
- PR #32 also reports a missing `ROUNDED` in CBACT04C. The interest `COMPUTE` ([CBACT04C.cbl:464-465](../app/cbl/CBACT04C.cbl#L464-L465)) has no `ROUNDED`, and the program has none (C26). Outside this assessment's scope (CBTRN02C).

## 5. Sample-data coverage

### 5.1 Facts about the sample data

| Item | Sample data | Count | Effect on test cases |
|---|---|---|---|
| Daily records | dailytran.txt | 300 (C5) | – |
| Type 01 "Purchase" with positive amount / type 03 "Credit" with negative amount | dailytran.txt; [trantype.txt:1](../app/data/ASCII/trantype.txt#L1), [:3](../app/data/ASCII/trantype.txt#L3) | 250 / 50; no other combination (C6) | P5 both branches covered |
| Zero amounts | dailytran.txt | 0 (C7) | P5 zero branch needs a synthetic record |
| Cards missing from cardxref.txt | dailytran vs cardxref | 0 of 50 (C8) | V1 reject needs a synthetic record |
| Accounts missing from acctdata.txt | cardxref vs acctdata | 0 of 50 (C9) | V2 reject needs a synthetic record |
| Records with origin date after account expiry | all origin dates in 2022 (C10); earliest expiry 2023-01-06 (C11); CBTRN02C never changes expiry | 0 | V4 and V5 need synthetic records |
| Over-limit rejects (trace in file order; same result from the oracle, [03b](03b-oracle-comparison.md)) | dailytran, cardxref, acctdata | 38 of 300, all reason 102, in 17 accounts; 262 posted (C20) | V3 covered. The 17 accounts are exactly those whose static bound exceeds the limit (C12) |
| Category keys not yet in tcatbal.txt | (account, type, category) from dailytran vs tcatbal | 50 of 100 distinct keys (C13) | P2 and P3 covered |
| Duplicate transaction IDs | dailytran.txt | 0 (C14) | E4 needs a synthetic duplicate |
| Starting cycle credit/debit | acctdata.txt | 0.00 on all 50 accounts (C15) | F1 appears only after a credit posts (line 155) |

### 5.2 What the sample cannot test

| Need | Rules |
|---|---|
| Synthetic record | V1 reject, V2 reject, V3 equal to limit, V3 credit rejected, V4 reject, V5, P3 on a key created in the same run, P5 zero amount, E4 duplicate `TRAN-ID`, D3 and D4 overflow, non-numeric amount (§3.6). D3, D4 and the P2 FILLER cases have been run under GnuCOBOL ([03b §6.4](03b-oracle-comparison.md#64-synthetic-records)). The others, except the non-numeric amount, have been run with the [rebuild's cases](rebuild/README.md#does-it-match-the-original). |
| Fault injection (I/O error) | P7, E1, E2 other status, E3 other status, E5, E6, E8, E10 |
| Exclude from comparison | `TRAN-PROC-TS` (clock, P6), TRANSACT FILLER (O3), FILLER of TCATBAL records created in the run (P2) |
| UNKNOWN | O2: TRANSACT state before the run |

## 6. Open Questions

| # | Question | Evidence |
|---|---|---|
| 1 | Is F1 intended? Should the over-limit test net credits against purchases? UNKNOWN. A business owner must decide before the rebuild departs from parity. | [L403-L405](../app/cbl/CBTRN02C.cbl#L403-L405), [L548-L552](../app/cbl/CBTRN02C.cbl#L548-L552) |
| 2 | Should a record failing both V3 and V4 carry both reasons? UNKNOWN. | [L407-L420](../app/cbl/CBTRN02C.cbl#L407-L420) |
| 3 | TRANSACT is opened `OUTPUT`. Does POSTTRAN need an empty TRANSACT (e.g. after TRANBKP)? What happens if the KSDS already has records? UNKNOWN, and the scheduler order does not settle it (01-inventory Open Questions 5 and 6). | [L256](../app/cbl/CBTRN02C.cbl#L256), [TRANBKP.jcl:37-62](../app/jcl/TRANBKP.jcl#L37-L62) |
| 4 | What does production put in `DALYTRAN-ORIG-TS` and `ACCT-EXPIRAION-DATE`? V4 only works if both start with `YYYY-MM-DD`. UNKNOWN. | [L414](../app/cbl/CBTRN02C.cbl#L414) |
| 5 | Is the ASCII `dailytran.txt` the same data as EBCDIC `DALYTRAN.PS`? Inference (High) from the names; not byte-compared. | [app/data/EBCDIC](../app/data/EBCDIC) |
| 6 | What does the TRANSACT FILLER (bytes 331–350) contain after posting on z/OS? And the FILLER of a TCATBAL record created before the first successful TCATBAL read (P2)? UNKNOWN; parity tests should exclude both. Under GnuCOBOL they are spaces, or X'00' with `-fdefaultbyte=0` ([03b](03b-oracle-comparison.md) N2, §6.4). | O3, P2 |
| 7 | Does RC 4 (rejects present) stop the next scheduled job? UNKNOWN; not visible in the CA-7 listing. | [L229-L231](../app/cbl/CBTRN02C.cbl#L229-L231), [CardDemo.ca7:72-97](../app/scheduler/CardDemo.ca7#L72-L97) |
| 8 | Where do independent expected results come from? The test-case outcomes here come from the agent's own trace (C20), so a rebuild tested against them is tested against the same reading of the code. Inference (High): an independent oracle is needed, either CBTRN02C compiled and run (e.g. under GnuCOBOL) or real POSTTRAN output. Answered for the sample data: under GnuCOBOL the unmodified program matches the trace on all 24 checks ([03b](03b-oracle-comparison.md)). Real POSTTRAN output on z/OS would still be stronger. | [trace_sample.py](scripts/trace_sample.py) |
| 9 | Is CBACT04C's skip of the last account (F9) known, or does production run it with a trailing dummy TCATBAL record? UNKNOWN. | [CBACT04C.cbl:188-221](../app/cbl/CBACT04C.cbl#L188-L221) |
| 10 | What does IBM document for a size error with no `ON SIZE ERROR` (D3, D4) and for `INITIALIZE` without `WITH FILLER` (P2), and does a negative result truncated to zero keep its sign? Answered from the IBM 6.4 manuals ([03b §6.6](03b-oracle-comparison.md#66-what-ibm-documents)): truncation, FILLER skipped, initial content undefined, +0 for zero arithmetic results. Still UNKNOWN: the sign of a truncated zero and the production compiler version and options ([03b](03b-oracle-comparison.md) Open Questions 4 and 5). | D3, D4, P2 |
| 11 | What daily volume and data quality does POSTTRAN see in production? UNKNOWN; the sample has 300 records (C5). Raised by the build spec ([05b](05b-build-spec-cbtrn02c.md)). | §5.1 |
| 12 | Which file status codes on the XREF and ACCOUNT reads count as transient, so the rebuild retries once before stopping ([05b §5](05b-build-spec-cbtrn02c.md#5-decisions-before-build), F8)? Not defined by the code, which tests only `INVALID KEY` ([L383-L391](../app/cbl/CBTRN02C.cbl#L383-L391), [L395-L421](../app/cbl/CBTRN02C.cbl#L395-L421)). UNKNOWN; operations to list them. | F8, E6 |

---

## Appendix – Count commands

Run from the repo root. Inside table cells, `\|` stands for a plain `|`. Offsets in `cut`/`substr` follow §1.2.

| ID | Command | Result |
|---|---|---|
| C1 | `for w in 'GO TO' THRU 'ALTER ' EVALUATE 'ON SIZE ERROR' ROUNDED; do grep -c -- "$w" app/cbl/CBTRN02C.cbl; done` | 0 each |
| C2 | `wc -l < app/cbl/CBTRN02C.cbl` | 731 |
| C3 | `for w in DALYTRAN-PROC-TS ACCT-ACTIVE-STATUS ACCT-CASH-CREDIT-LIMIT; do grep -c $w app/cbl/CBTRN02C.cbl; done` | 0 each |
| C4 | `cut -c143 app/data/ASCII/dailytran.txt \| sort -u \| awk '{s=s $0} END{print s, NR}'` | 20 distinct last bytes: `{`, A–I, `}`, J–R |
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
| C20 | `python3 -I assessment/scripts/trace_sample.py` ([script](scripts/trace_sample.py)) | 300 records; 262 posted; 38 rejected in 17 accounts, all reason 102; RC 4; rejected accounts within the C12 bound: True; 20 rejects pass the net formula; 0 equal to the limit; 0 credits rejected; 50 TCATBAL creates, 212 updates; first posted after a reject: line 17; TCATBAL update of a key created this run: none; max \|WS-TEMP-BAL\| 4440.42; max \|TRAN-CAT-BAL\| 4081.98; max \|ACCT-CURR-BAL\| 4212.54 |
| C21 | `awk -f assessment/scripts/trace_v3_check.awk app/data/ASCII/cardxref.txt app/data/ASCII/acctdata.txt app/data/ASCII/dailytran.txt` ([script](scripts/trace_v3_check.awk)): separate implementation of V3 + P5, cross-checks C20 | 38 rejects, 17 accounts |
| C22 | `grep -n 'ACCT-CURR-CYC' app/cbl/CBTRN02C.cbl \| cut -d: -f1` | 403, 404, 549, 551 (two reads in V3, two ADDs in P5; no reset) |
| C23 | `grep -cE '^ +CLOSE ' app/cbl/CBTRN02C.cbl` | 6 |
| C24 | `grep -n NUMERIC app/cbl/CBTRN02C.cbl \| cut -d: -f1` | 715 |
| C25 | `grep -nE 'END-OF-FILE\|1050-UPDATE-ACCOUNT' app/cbl/CBACT04C.cbl \| cut -d: -f1` | 137 (VALUE 'N'), 188, 189, 191, 196, 220, 340 (the only `MOVE 'Y'`), 350 |
| C26 | `grep -c ROUNDED app/cbl/CBACT04C.cbl` | 0 |
