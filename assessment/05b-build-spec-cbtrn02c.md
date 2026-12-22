# 05b – Build Spec: CBTRN02C, Slice 1 of the First Project

Detail behind slice 1 (posting) of the [project scope](05-scope.md). Until 2026-12-22 this document was `05-scope.md`; its section numbers are unchanged, so "05 §1" to "05 §6" in the failure log, the review log and commit messages means the sections here. The expansion list that log rows 57, 61 and 78 discuss was replaced; it is in the git history (commit 636ac3b).

**Status, 2026-12-22:** built as [rebuild/](rebuild/README.md), using the recommended defaults in §5. Not done: z/OS confirmation, the VSAM adapter (§3), and running the original under read or write errors, except the duplicate ID. The last three rows of §5 were added after the build and approved by the reviewer ([human-review-log.md](human-review-log.md)).

## 1. Technical qualification

- **System**: AWS CardDemo, mainframe credit-card application (COBOL, CICS, VSAM, JCL); 31 COBOL programs, 20,650 lines ([01 §1.1](01-inventory.md#11-base-application) row "COBOL source total / lines"; [01 C5, C6](01-inventory.md#appendix--count-commands)).
- **Module**: CBTRN02C, batch daily posting (job POSTTRAN), 731 lines ([03 C2](03-business-rules.md#appendix--count-commands)).
- **Integrations**: six files ([03 §1.1](03-business-rules.md#11-files) table); no `EXEC CICS` ([01 §1.1](01-inventory.md#11-base-application)); only `CALL`: `CEE3ABD`, abend ([02 §4](02-dependency-map.md#4-static-calls)).
- **Access needed**: production compiler options, or one z/OS run; production POSTTRAN files; operations runbook; business owner.
- **Feasibility of an agent-assisted rebuild with automated parity validation against the legacy program** (agents rebuild, an automated validator proves parity with the legacy program). Inference (High): feasible; unmodified source under GnuCOBOL matches the agent's trace: 24 of 24 checks ([03b §2](03b-oracle-comparison.md#2-cbtrn02c-oracle-vs-trace) table; [03b C51](03b-oracle-comparison.md#appendix--count-commands)). Open: z/OS, §5.

## 2. Unit of work

Rebuild CBTRN02C in Python on the same record layouts; outputs byte-identical to §4's expected results.

## 3. In / out of scope

- **In**: rules V1–V7, P1–P8, E1–E10, O1–O4, D1–D5 ([03 §3](03-business-rules.md#3-rules-catalog)); VSAM keyed-file adapter; parity harness; synthetic records.
- **Out** of this slice: CBACT04C (slice 2; defect F9, [03b §4](03b-oracle-comparison.md#4-f9-confirmed)); online screens; other batch jobs; JCL, scheduler changes; data migration, EBCDIC conversion; behaviour changes not approved in §5.

## 4. Acceptance criteria

1. Sample data: DALYREJS, ACCOUNT, TCATBAL, TRANSACT, return code, SYSOUT counts and create messages equal the oracle's byte for byte ([03b §2](03b-oracle-comparison.md#2-cbtrn02c-oracle-vs-trace)).
2. Synthetic records for every case in [03 §5.2](03-business-rules.md#52-what-the-sample-cannot-test); expected results from the oracle, except D4 zero sign, fault cases and non-numeric values ([03 §3.6](03-business-rules.md#36-not-validated-absence-confirmed-by-search)): z/OS run, rule text or §5 decision.
3. Excluded bytes ([03b §6.2](03b-oracle-comparison.md#62-bytes-not-compared-with-the-trace) table): TRANSACT 305–330 (clock; format checked) and 331–350 (O3); TCATBAL 29–50 of created records (P2).

## 5. Decisions before build

| Item | Question | Recommended default | Why |
|---|---|---|---|
| [F1](03-business-rules.md#4-findings-for-the-modernization-decision) | Should a credit make the over-limit test stricter for later purchases? | Keep as coded | Parity is the acceptance test. A change is a separate, tested release. |
| [F2](03-business-rules.md#4-findings-for-the-modernization-decision) | When V3 and V4 both fail, report both reasons? | Keep: [103](03-business-rules.md#31-validation-reject-reasons) (V4) only | DALYREJS has one reason field (O1). |
| [F4](03-business-rules.md#4-findings-for-the-modernization-decision) | An abend in the TRANSACT write leaves ACCOUNT and TCATBAL updated, so a rerun posts twice (confirmed under GnuCOBOL; Inference (High) on z/OS). | All or nothing per run: write new files, replace the old ones only on success | Outputs of a clean run are unchanged; a rerun after a failure is safe. Fault-case behaviour (P7, E4) changes. |
| [F8](03-business-rules.md#4-findings-for-the-modernization-decision) | An I/O error other than "not found" on the XREF or ACCOUNT read is not trapped; the record may post without V3/V4 (Inference (Med)). | Retry the read once on a transient file status (which statuses: [03 Open Question 12](03-business-rules.md#6-open-questions)). If it fails again, or on any other status, stop the run with an abend, as the program's other fatal errors do (code 999, [CBTRN02C.cbl:707-711](../app/cbl/CBTRN02C.cbl#L707-L711)), and log the failing key and file status. **Business-owner option**: after a failed retry, write the record to DALYREJS with a new reason code 104 (proposed; description text to be agreed; CBTRN02C uses [100](../app/cbl/CBTRN02C.cbl#L385), [101](../app/cbl/CBTRN02C.cbl#L397), [102](../app/cbl/CBTRN02C.cbl#L410), [103](../app/cbl/CBTRN02C.cbl#L417) and [109](../app/cbl/CBTRN02C.cbl#L556)) and continue. It counts as a reject, so it is in the rejected count and sets RC 4 (E7, [L228-L231](../app/cbl/CBTRN02C.cbl#L228-L231)). A circuit breaker stops the run at the 3rd such error (proposed threshold). The option covers only these two reads: errors once posting starts (E3, E4, E5) are not quarantined, because TCATBAL or ACCOUNT may already be updated (P7). | Depends on F4 (all or nothing per run): a stop commits nothing, so a rerun is safe. Inference (High): the abend also makes the JCL delete the new reject file ([POSTTRAN.jcl:34](../app/jcl/POSTTRAN.jcl#L34), `DISP=(NEW,CATLG,DELETE)`). Without F4, a rerun after a stop posts earlier records twice, if TRANSACT is emptied first (confirmed under GnuCOBOL; Inference (High) on z/OS, F4, [03 Open Question 3](03-business-rules.md#6-open-questions)). The two reads run in validation, before posting ([CBTRN02C.cbl:210-215](../app/cbl/CBTRN02C.cbl#L210-L215)), so quarantine leaves no partial update. Posting an unvalidated record is unsafe; only fault injection reaches this path (E6). Refines 03's plain fail-fast. |
| [Open Question 3](03-business-rules.md#6-open-questions) | What must TRANSACT hold when POSTTRAN starts? | Empty, as after TRANBKP, which deletes and redefines it ([02 §2.1](02-dependency-map.md#21-data-flow-between-jobs)); the oracle run also starts without the file ([03b §1](03b-oracle-comparison.md#1-method)). | `OPEN OUTPUT` (O2). The job order is UNKNOWN: operations must confirm TRANBKP runs first. |
| [F5](03-business-rules.md#4-findings-for-the-modernization-decision) | Results above the `WS-TEMP-BAL` capacity are truncated, so some over-limit transactions post (D3). Keep? | Keep as coded | Parity is the acceptance test; no sample value is near capacity ([03b §6.1](03b-oracle-comparison.md#61-capacities-and-bounds) table). |
| [D4](03-business-rules.md#35-data-types-a-rebuild-must-match) zero sign | After an overflow to zero, write +0 or −0? GnuCOBOL writes −0; IBM documents +0 for zero results of arithmetic statements ([03b §6.6](03b-oracle-comparison.md#66-what-ibm-documents) I6). | +0; confirm in the z/OS run | The oracle is not the production compiler for this byte. Only values above field capacity reach it. |
| [Non-numeric amount](03-business-rules.md#36-not-validated-absence-confirmed-by-search) | What happens when `DALYTRAN-AMT` is not numeric? IBM leaves the result undefined; the NUMCHECK option gives no check (default), a warning, or an abend ([03b §6.6](03b-oracle-comparison.md#66-what-ibm-documents) I10). | Stop the run and report the record | Same as the abend setting. Posting an undefined amount is unsafe. Confirm the production options. |
| [Open Question 4](03-business-rules.md#6-open-questions) | What date format do `DALYTRAN-ORIG-TS` and `ACCT-EXPIRAION-DATE` use in production? | Compare as text, as coded; list dates not in `YYYY-MM-DD` form in a separate data-quality file, not SYSOUT | V4 is correct only for that format (D5). SYSOUT stays byte-identical. |
| Other values that are not numbers (added 2026-12-22) | What happens when a category code, a merchant ID, or a balance or limit on an account being posted is not numeric? CBTRN02C does not check ([03 §3.6](03-business-rules.md#36-not-validated-absence-confirmed-by-search)). | Stop the run and report the record | Same reason as the non-numeric amount. |
| Account update fails (added 2026-12-22) | CBTRN02C carries on and still writes the transaction ([L554-L559](../app/cbl/CBTRN02C.cbl#L554-L559), E5). Keep? | Stop the run | The transaction would be recorded without changing the balance. With F4, nothing from the stopped run is saved. |
| Malformed files (added 2026-12-22) | What happens when a daily record is not 350 bytes, or a master file has a duplicate key or a record that is too long? | Stop the run | The original's file definitions fix the record length ([L65-L97](../app/cbl/CBTRN02C.cbl#L65-L97)), and its keyed files can't hold duplicate keys. Text files allow both. |

## 6. Risks, size, expansion

**Risks**

- Compiler-dependent; production compiler and options UNKNOWN ([03b §6.6](03b-oracle-comparison.md#66-what-ibm-documents) last table, [03b Open Question 5](03b-oracle-comparison.md#8-open-questions)): FILLER bytes in P2 and O3 (excluded, §4); D4 zero sign and non-numeric values (§5).
- Overflow truncation (D3, D4) is documented by IBM. Inference (High): some over-limit transactions post, as under GnuCOBOL ([03b §6.4](03b-oracle-comparison.md#64-synthetic-records) table); F5 in §5.
- Oracle is GnuCOBOL; z/OS parity unproven ([03b §7](03b-oracle-comparison.md#7-limits-of-this-oracle)). ASCII sample not byte-compared with EBCDIC ([03 Open Question 5](03-business-rules.md#6-open-questions)).
- RC 4 ([03b §2](03b-oracle-comparison.md#2-cbtrn02c-oracle-vs-trace) row 5) may stop the next job ([03 Open Question 7](03-business-rules.md#6-open-questions)).
- Production volume and data quality: UNKNOWN ([03 Open Question 11](03-business-rules.md#6-open-questions)).

**Size** (Inference (Med), estimates; one engineer plus agents): rebuild and sample parity 2 days; synthetic and fault cases 2 days; z/OS confirmation 1–2 days plus access lead time. Total 5–6 days.

**Expansion**: the rest of the first project and the projects after it are sized in [05 §2](05-scope.md#2-in-scope) and [05 §7](05-scope.md#7-next-projects).
