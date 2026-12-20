# 05 – Scope: First Modernization Project, CBTRN02C (Day 4)

Counts come from [01](01-inventory.md), [03](03-business-rules.md) and [03b](03b-oracle-comparison.md); their appendices hold the commands.

## 1. Technical qualification

- **System**: AWS CardDemo, a mainframe credit-card application (COBOL, CICS, VSAM, JCL); 31 COBOL programs, 20,650 lines ([01 §1.1](01-inventory.md#11-base-application)).
- **Module**: CBTRN02C, batch daily posting (job POSTTRAN), 731 lines ([03](03-business-rules.md)); posts or rejects each daily transaction.
- **Integrations**: six files ([03 §1.1](03-business-rules.md#11-files)); no `EXEC CICS` ([01 §1.1](01-inventory.md#11-base-application)); only `CALL`: `CEE3ABD`, abend ([02 §4](02-dependency-map.md#4-static-calls)).
- **Access needed**: production compiler and LE options, or one z/OS run; production POSTTRAN inputs and outputs; operations runbook; business owner.
- **8090-style delivery** (assumed: agents rebuild, an automated validator proves parity with the legacy program). Inference (High): feasible; the unmodified source runs under GnuCOBOL and matches the agent's trace on 24 of 24 checks ([03b §2](03b-oracle-comparison.md#2-cbtrn02c-oracle-vs-trace)). Open: z/OS confirmation, most synthetic cases, §5.

## 2. Unit of work

Rebuild CBTRN02C in Python on the same record layouts, byte-identical to the oracle except §4's exclusions.

## 3. In / out of scope

- **In**: rules V1–V7, P1–P8, E1–E10, O1–O4, D1–D5 ([03 §3](03-business-rules.md#3-rules-catalog)); keyed-file adapter for VSAM; parity harness; synthetic records.
- **Out**: CBACT04C and its defect F9 ([03b §4](03b-oracle-comparison.md#4-f9-confirmed)); online screens; other batch jobs; JCL and scheduler changes; data migration and EBCDIC conversion; behaviour changes not approved in §5.

## 4. Acceptance criteria

1. Sample data: DALYREJS, ACCOUNT, TCATBAL, TRANSACT, return code, SYSOUT counts and create messages equal the oracle's byte for byte ([03b §2](03b-oracle-comparison.md#2-cbtrn02c-oracle-vs-trace)).
2. Synthetic records for every case in [03 §5.2](03-business-rules.md#52-what-the-sample-cannot-test), expected results from the oracle; fault cases and the non-numeric amount ([03 §3.6](03-business-rules.md#36-not-validated-absence-confirmed-by-search)) against the rule text or an approved §5 decision.
3. Excluded bytes ([03b §6.2](03b-oracle-comparison.md#62-bytes-not-compared-with-the-trace)): TRANSACT 305–330 (clock; format checked) and 331–350 (O3); TCATBAL 29–50 of created records (P2).

## 5. Decisions before build

| Item | Question | Recommended default | Why |
|---|---|---|---|
| [F1](03-business-rules.md#4-findings-for-the-modernization-decision) | Should a credit make the over-limit test stricter for later purchases? | Keep as coded | Parity is the acceptance test. A change is a separate, tested release. |
| [F2](03-business-rules.md#4-findings-for-the-modernization-decision) | When V3 and V4 both fail, report both reasons? | Keep: 103 only | DALYREJS has one reason field (O1). |
| [F4](03-business-rules.md#4-findings-for-the-modernization-decision) | An abend in the TRANSACT write leaves ACCOUNT and TCATBAL updated, so a rerun posts twice (Inference (High)). | All or nothing per run: write new files, replace the old ones only on success | Outputs of a clean run are unchanged; a rerun after a failure is safe. Fault-case behaviour (P7, E4) changes. |
| [F8](03-business-rules.md#4-findings-for-the-modernization-decision) | An I/O error other than "not found" on the XREF or ACCOUNT read is not trapped; the record may post without V3/V4 (Inference (Med)). | Fail fast: stop the run | 03's recommendation. Posting an unvalidated record is unsafe; only fault injection reaches this path (E6). |
| [Open Question 3](03-business-rules.md#6-open-questions) | What must TRANSACT hold when POSTTRAN starts? | Empty, as after TRANBKP, which deletes and redefines it ([02 §2.1](02-dependency-map.md#21-data-flow-between-jobs)); the oracle run also starts without the file ([03b §1](03b-oracle-comparison.md#1-method)). | `OPEN OUTPUT` (O2). The job order is UNKNOWN: operations must confirm TRANBKP runs first. |
| [Open Question 4](03-business-rules.md#6-open-questions) | What date format do `DALYTRAN-ORIG-TS` and `ACCT-EXPIRAION-DATE` use in production? | Compare as text, as coded; list dates not in `YYYY-MM-DD` form in a separate data-quality file, not SYSOUT | V4 is correct only for that format (D5). SYSOUT stays byte-identical. |

## 6. Risks, size, expansion

**Risks**

- Compiler-dependent ([03b §6.5](03b-oracle-comparison.md#65-outcome)): FILLER bytes in P2 and O3 (excluded, §4).
- Unverified on the production compiler, Inference (Med): overflow truncation (D3, D4; under GnuCOBOL some over-limit transactions post), negative-zero sign (N4), non-numeric amount abend.
- Oracle is GnuCOBOL; z/OS parity unproven ([03b §7](03b-oracle-comparison.md#7-limits-of-this-oracle)). ASCII sample not byte-compared with EBCDIC input (03 Open Question 5).
- RC 4 may stop the next job (03 Open Question 7).
- Production volume and data quality: UNKNOWN (03 Open Question 11).

**Size** (Inference (Med), one engineer with agent support): rebuild and sample parity 2 days; synthetic and fault cases 2 days; z/OS confirmation 1–2 days plus access lead time. Total 5–6 days.

**Expansion plan**, in order ([02 §2.1](02-dependency-map.md#21-data-flow-between-jobs), [§3](02-dependency-map.md#3-program-to-file-matrix)):

1. CBACT04C (INTCALC): reads TCATBAL and updates ACCOUNT, both POSTTRAN outputs; oracle already runs it; sample group IDs blank ([03b](03b-oracle-comparison.md) N3).
2. TRANBKP, COMBTRAN: IDCAMS and SORT only; back up TRANSACT, then reload it from backup plus interest.
3. CBTRN03C (TRANREPT): report from a TRANSACT copy; writes only the report.
4. CBSTM03A/B (CREASTMT): statements from TRANSACT, account, cross-reference and customer data.
5. COTRN02C, COBIL00C: online programs that also write TRANSACT; need CICS screen redesign.
