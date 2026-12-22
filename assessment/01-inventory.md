# 01 – System Inventory (Day 1)

Scope: the base CardDemo application under `app/` (COBOL, CICS, VSAM, JCL). Optional modules (`app/app-*`) are counted in §1.2 only, not inventoried in detail.
Every number below comes from a command in the [Appendix](#appendix--count-commands). Inferences are labelled `Inference (High/Med/Low):`.

## 1. Counts

### 1.1 Base application

| Artifact | Location | Count | Note |
|---|---|---|---|
| COBOL source, `CO*` prefix | `app/cbl` | 18 (C1) | 17 contain `EXEC CICS` (C2). `COBSWAIT` has the `CO` prefix but is batch: header says "BATCH COBOL Program" ([COBSWAIT.cbl:4](../app/cbl/COBSWAIT.cbl#L4)) and it runs in JCL ([WAITSTEP.jcl:22](../app/jcl/WAITSTEP.jcl#L22)). |
| COBOL source, `CB*` prefix (batch) | `app/cbl` | 12 (C3) | None contain `EXEC CICS`. |
| COBOL source, other prefix | `app/cbl` | 1 (C4) | `CSUTLDTC`, a date-validation subprogram called by CICS programs. |
| COBOL source total / lines | `app/cbl` | 31 (C5) / 20,650 lines (C6) | |
| Copybooks (data, common) | `app/cpy` | 30 (C7) | `UNUSED1Y` is not copied by any program (C26). `COCOM01Y` (`CARDDEMO-COMMAREA`, [COCOM01Y.cpy:19](../app/cpy/COCOM01Y.cpy#L19)) is the COMMAREA copied by 17 programs (C40). Copybooks that are not the record layout of a data file in §3 are not listed one by one. |
| Copybooks generated from BMS | `app/cpy-bms` | 17 (C8) | One per mapset. |
| BMS mapsets | `app/bms` | 17 (C9) | |
| JCL members | `app/jcl` | 38 (C10) | Across `app/jcl` and `app/proc`, 105 job steps (C36): 12 run an application program (`PGM=CB*`/`CO*`, C20). The rest: IDCAMS 62, SDSF 8, IEBGENER 6, SORT 5, IEFBR14 5, IKJEFT1B 1, FTP 1, DFHCSDUP 1, and 4 calls of the cataloged PROC `REPROC` (C36). |
| Cataloged PROCs | `app/proc` | 2 (C11) | `REPROC`, `TRANREPT`. |
| Assembler programs / macros | `app/asm`, `app/maclib` | 2 (C12) / 2 (C13) | `COBDATFT`, `MVSWAIT`. |
| Sample data, ASCII | `app/data/ASCII` | 9 (C14) | Zoned-decimal numerics keep sign overpunch, e.g. `{` = +0 ([tcatbal.txt:1](../app/data/ASCII/tcatbal.txt#L1)). |
| Sample data, EBCDIC | `app/data/EBCDIC` | 13 (C15) | Binary; includes `USRSEC.PS`, which has no ASCII counterpart. `ACCDATA.PS` is byte-identical to `ACCTDATA.PS`, and no JCL, PROC or program names it (C41). |
| CICS CSD definitions | `app/csd/CARDDEMO.CSD` | 18 transactions, 18 programs, 8 files, 17 mapsets, 1 TD queue, 2 libraries (C16–C19, C38) | TD queue `JOBS` is `TYPE(EXTRA)` with `DDNAME(INREADER)` ([CSD:499-501](../app/csd/CARDDEMO.CSD#L499-L501)); CORPT00C writes job text to it (§2.1). Inference (High): `INREADER` is the JES internal reader, so CICS submits batch jobs this way. Library `COM2DOLL` is `STATUS(DISABLED)` ([CSD:494-495](../app/csd/CARDDEMO.CSD#L494-L495)); `CARDDLIB` is enabled ([CSD:489-490](../app/csd/CARDDEMO.CSD#L489-L490)). |
| Scheduler definitions | `app/scheduler` | 2 | CA-7 listing and Control-M XML. |
| IDCAMS catalog listing | `app/catlg` | 1 file, 3,956 lines (C39) | `LISTCAT LEVEL(AWS.M2.CARDDEMO) ALL` output ([LISTCAT.txt:3-4](../app/catlg/LISTCAT.txt#L3-L4)). |
| Control members | `app/ctl` | 1 file (C39) | `REPROCT.ctl` holds the IDCAMS `REPRO` statement ([REPROCT.ctl:15](../app/ctl/REPROCT.ctl#L15)) that PROC `REPROC` reads from `&CNTLLIB(REPROCT)` ([REPROC.prc:28](../app/proc/REPROC.prc#L28)). |

### 1.2 Optional modules (counted, not inventoried)

| Module | Files | COBOL | of which CICS | BMS | JCL | Copybooks | Technologies |
|---|---|---|---|---|---|---|---|
| `app-authorization-ims-db2-mq` | 40 | 8 | 4 | 2 | 5 | 9 | IMS DB, DB2, MQ |
| `app-transaction-type-db2` | 27 | 3 | 2 | 2 | 3 | 2 | DB2 |
| `app-vsam-mq` | 4 | 2 | 2 | 0 | 0 | 0 | VSAM, MQ |

Counts: C25. The base menus link into two optional modules: main-menu option 11 is `COPAUS0C` ([COMEN02Y.cpy:86-90](../app/cpy/COMEN02Y.cpy#L86-L90)), and admin options 5–6 are `COTRTLIC`/`COTRTUPC` ([COADM02Y.cpy:46-53](../app/cpy/COADM02Y.cpy#L46-L53)). `COMEN01C` checks with `EXEC CICS INQUIRE PROGRAM` that `COPAUS0C` is installed before it transfers control ([COMEN01C.cbl:146-165](../app/cbl/COMEN01C.cbl#L146-L165)).

## 2. Programs

Legend for files: R = read, B = browse (STARTBR/READNEXT/READPREV), W = write, U = read for update + REWRITE, D = DELETE. Online file names are CICS FILE names from the CSD; batch names are COBOL `ASSIGN` DD names.

### 2.1 Online (CICS) – 17 programs

| Program | Purpose (from header) | Files | Transfers control to | TransID |
|---|---|---|---|---|
| COSGN00C | Sign-on screen ([L5](../app/cbl/COSGN00C.cbl#L5)) | USRSEC R ([L211](../app/cbl/COSGN00C.cbl#L211-L219)) | XCTL `COADM01C` if admin, else `COMEN01C` ([L230-L240](../app/cbl/COSGN00C.cbl#L230-L240)) | CC00 ([CSD:378-379](../app/csd/CARDDEMO.CSD#L378-L379)) |
| COMEN01C | Main menu, regular users ([L5](../app/cbl/COMEN01C.cbl#L5)) | none. `WS-USRSEC-FILE` is declared ([L39](../app/cbl/COMEN01C.cbl#L39)) and never referenced again | XCTL to the program in the option table `COMEN02Y` (11 options); `COSGN00C` on exit ([L146-L203](../app/cbl/COMEN01C.cbl#L146-L203)) | CM00 ([CSD:399-400](../app/csd/CARDDEMO.CSD#L399-L400)) |
| COADM01C | Admin menu ([L5](../app/cbl/COADM01C.cbl#L5)) | none. `WS-USRSEC-FILE` declared only ([L39](../app/cbl/COADM01C.cbl#L39)) | XCTL to the program in `COADM02Y` (6 options); `COSGN00C` on exit ([L140-L170](../app/cbl/COADM01C.cbl#L140-L170)) | CA00 ([CSD:327-328](../app/csd/CARDDEMO.CSD#L327-L328)) |
| COACTVWC | Account view ([L4](../app/cbl/COACTVWC.cbl#L4)) | CXACAIX R, ACCTDAT R, CUSTDAT R ([L727-L834](../app/cbl/COACTVWC.cbl#L727-L834)). `CARDDAT`, `CARDAIX` declared only ([L186-L191](../app/cbl/COACTVWC.cbl#L186-L191), C43) | XCTL to calling program or `COMEN01C` ([L336-L352](../app/cbl/COACTVWC.cbl#L336-L352)) | CAVW ([CSD:317-318](../app/csd/CARDDEMO.CSD#L317-L318)) |
| COACTUPC | Account update ([L4](../app/cbl/COACTUPC.cbl#L4)) | CXACAIX R; ACCTDAT U; CUSTDAT U ([L3654-L4095](../app/cbl/COACTUPC.cbl#L3654-L4095)). `CARDDAT`, `CARDAIX` declared only ([L577-L580](../app/cbl/COACTUPC.cbl#L577-L580), C43) | XCTL to caller or `COMEN01C` ([L939-L959](../app/cbl/COACTUPC.cbl#L939-L959)); CALL `CSUTLDTC` via copybook `CSUTLDPY` ([L4232](../app/cbl/COACTUPC.cbl#L4232), [CSUTLDPY.cpy:293](../app/cpy/CSUTLDPY.cpy#L293)) | CAUP ([CSD:306-308](../app/csd/CARDDEMO.CSD#L306-L308)) |
| COCRDLIC | List credit cards ([L4](../app/cbl/COCRDLIC.cbl#L4)) | CARDDAT B ([L1129-L1375](../app/cbl/COCRDLIC.cbl#L1129-L1375)). `CARDAIX` declared only ([L215-L217](../app/cbl/COCRDLIC.cbl#L215-L217), C43) | XCTL `COMEN01C` ([L392-L405](../app/cbl/COCRDLIC.cbl#L392-L405)), `COCRDSLC` ([L526-L541](../app/cbl/COCRDLIC.cbl#L526-L541)), `COCRDUPC` ([L554-L569](../app/cbl/COCRDLIC.cbl#L554-L569)) | CCLI ([CSD:357-358](../app/csd/CARDDEMO.CSD#L357-L358)) |
| COCRDSLC | Card detail view ([L4](../app/cbl/COCRDSLC.cbl#L4)) | CARDDAT R ([L736-L745](../app/cbl/COCRDSLC.cbl#L736-L745)). A `CARDAIX` read exists in paragraph `9150-GETCARD-BYACCT` ([L779-L790](../app/cbl/COCRDSLC.cbl#L779-L790)), but nothing performs it; only `9100` is performed ([L728-L729](../app/cbl/COCRDSLC.cbl#L728-L729), C37) | XCTL to caller or `COMEN01C` ([L318-L334](../app/cbl/COCRDSLC.cbl#L318-L334)) | CCDL ([CSD:347-348](../app/csd/CARDDEMO.CSD#L347-L348)) |
| COCRDUPC | Card update. Header text is copied from COCRDSLC ("credit card detail request", [L4](../app/cbl/COCRDUPC.cbl#L4)) | CARDDAT U ([L1382-L1484](../app/cbl/COCRDUPC.cbl#L1382-L1484)). `CARDAIX` declared only ([L253-L254](../app/cbl/COCRDUPC.cbl#L253-L254), C43) | XCTL to caller or `COMEN01C` ([L451-L476](../app/cbl/COCRDUPC.cbl#L451-L476)) | CCUP ([CSD:367-369](../app/csd/CARDDEMO.CSD#L367-L369)) |
| COTRN00C | List transactions ([L5](../app/cbl/COTRN00C.cbl#L5)) | TRANSACT B ([L593-L694](../app/cbl/COTRN00C.cbl#L593-L694)) | XCTL `COTRN01C` ([L188-L194](../app/cbl/COTRN00C.cbl#L188-L194)); `COMEN01C` ([L123](../app/cbl/COTRN00C.cbl#L123)) | CT00 ([CSD:419-420](../app/csd/CARDDEMO.CSD#L419-L420)) |
| COTRN01C | View one transaction ([L5](../app/cbl/COTRN01C.cbl#L5)) | TRANSACT R with `UPDATE` option, never rewritten ([L269-L278](../app/cbl/COTRN01C.cbl#L269-L278)) | XCTL `COMEN01C` ([L117](../app/cbl/COTRN01C.cbl#L117)), `COTRN00C` ([L126](../app/cbl/COTRN01C.cbl#L126)) | CT01 ([CSD:429-430](../app/csd/CARDDEMO.CSD#L429-L430)) |
| COTRN02C | Add a transaction ([L5](../app/cbl/COTRN02C.cbl#L5)) | CXACAIX R, CCXREF R, TRANSACT B + W ([L578-L722](../app/cbl/COTRN02C.cbl#L578-L722)). ACCTDAT declared ([L40](../app/cbl/COTRN02C.cbl#L40)), not accessed | CALL `CSUTLDTC` ([L393](../app/cbl/COTRN02C.cbl#L393), [L413](../app/cbl/COTRN02C.cbl#L413)); XCTL `COMEN01C` ([L138](../app/cbl/COTRN02C.cbl#L138)) | CT02 ([CSD:439-440](../app/csd/CARDDEMO.CSD#L439-L440)) |
| COBIL00C | Bill payment, pay balance in full ([L5](../app/cbl/COBIL00C.cbl#L5)) | ACCTDAT U, CXACAIX R, TRANSACT B + W ([L345-L520](../app/cbl/COBIL00C.cbl#L345-L520)) | XCTL `COMEN01C` ([L130](../app/cbl/COBIL00C.cbl#L130)) | CB00 ([CSD:337-338](../app/csd/CARDDEMO.CSD#L337-L338)) |
| CORPT00C | Request transaction report by submitting batch JCL ([L5](../app/cbl/CORPT00C.cbl#L5)) | TD queue `JOBS` W ([L517-L522](../app/cbl/CORPT00C.cbl#L517-L522)). `TRANSACT` declared only ([L40](../app/cbl/CORPT00C.cbl#L40), C43). JCL text runs `PROC=TRANREPT` ([L94](../app/cbl/CORPT00C.cbl#L94)) | CALL `CSUTLDTC` ([L392](../app/cbl/CORPT00C.cbl#L392), [L412](../app/cbl/CORPT00C.cbl#L412)); XCTL `COMEN01C` ([L188](../app/cbl/CORPT00C.cbl#L188)) | CR00 ([CSD:409-410](../app/csd/CARDDEMO.CSD#L409-L410)) |
| COUSR00C | List users ([L5](../app/cbl/COUSR00C.cbl#L5)) | USRSEC B ([L588-L689](../app/cbl/COUSR00C.cbl#L588-L689)) | XCTL `COUSR02C` ([L192](../app/cbl/COUSR00C.cbl#L192)), `COUSR03C` ([L202](../app/cbl/COUSR00C.cbl#L202)), `COADM01C` ([L126](../app/cbl/COUSR00C.cbl#L126)) | CU00 ([CSD:449-450](../app/csd/CARDDEMO.CSD#L449-L450)) |
| COUSR01C | Add user ([L5](../app/cbl/COUSR01C.cbl#L5)) | USRSEC W ([L240](../app/cbl/COUSR01C.cbl#L240)) | XCTL `COADM01C` ([L94](../app/cbl/COUSR01C.cbl#L94)) | CU01 ([CSD:459-460](../app/csd/CARDDEMO.CSD#L459-L460)) |
| COUSR02C | Update user ([L5](../app/cbl/COUSR02C.cbl#L5)) | USRSEC U ([L322-L366](../app/cbl/COUSR02C.cbl#L322-L366)) | XCTL `COADM01C` ([L114](../app/cbl/COUSR02C.cbl#L114)) | CU02 ([CSD:469-470](../app/csd/CARDDEMO.CSD#L469-L470)) |
| COUSR03C | Delete user ([L5](../app/cbl/COUSR03C.cbl#L5)) | USRSEC R-for-update + D ([L269-L311](../app/cbl/COUSR03C.cbl#L269-L311)) | XCTL `COADM01C` ([L113](../app/cbl/COUSR03C.cbl#L113)) | CU03 ([CSD:479-480](../app/csd/CARDDEMO.CSD#L479-L480)) |

Every online program also has a path back to `COSGN00C` when it is entered without a COMMAREA, e.g. [COBIL00C.cbl:108](../app/cbl/COBIL00C.cbl#L108), [COUSR01C.cbl:79](../app/cbl/COUSR01C.cbl#L79). No online program uses `EXEC CICS LINK`. All program-to-program transfer is `XCTL` (C27).

### 2.2 Batch and utility – 14 programs

| Program | Purpose | Files (DD name: mode) | Calls | Run by |
|---|---|---|---|---|
| CBACT01C | Read account file, write it to three output formats ([L5](../app/cbl/CBACT01C.cbl#L5)) | ACCTFILE: R; OUTFILE, ARRYFILE, VBRCFILE: W ([L29-L48](../app/cbl/CBACT01C.cbl#L29-L48)) | `COBDATFT` (Assembler) ([L231](../app/cbl/CBACT01C.cbl#L231)) | READACCT |
| CBACT02C | Print card file ([L5](../app/cbl/CBACT02C.cbl#L5)) | CARDFILE: R ([L29-L32](../app/cbl/CBACT02C.cbl#L29-L32)) | – | READCARD |
| CBACT03C | Print card cross-reference file ([L5](../app/cbl/CBACT03C.cbl#L5)) | XREFFILE: R ([L29-L32](../app/cbl/CBACT03C.cbl#L29-L32)) | – | READXREF |
| CBCUS01C | Print customer file ([L5](../app/cbl/CBCUS01C.cbl#L5)) | CUSTFILE: R ([L29-L32](../app/cbl/CBCUS01C.cbl#L29-L32)) | – | READCUST |
| CBACT04C | Interest calculator ([L5](../app/cbl/CBACT04C.cbl#L5)) | TCATBALF: R; XREFFILE: R (random, alternate key `FD-XREF-ACCT-ID`); DISCGRP: R; ACCTFILE: U; TRANSACT: W ([L28-L56](../app/cbl/CBACT04C.cbl#L28-L56), [L236-L309](../app/cbl/CBACT04C.cbl#L236-L309)) | – | INTCALC |
| CBTRN01C | Header says "Post the records from daily transaction file" ([L5](../app/cbl/CBTRN01C.cbl#L5)), but every file is opened `INPUT` ([L254-L345](../app/cbl/CBTRN01C.cbl#L254-L345)). Code only looks up and DISPLAYs | DALYTRAN, CUSTFILE, XREFFILE, CARDFILE, ACCTFILE, TRANFILE: R ([L29-L62](../app/cbl/CBTRN01C.cbl#L29-L62)) | – | No JCL or scheduler entry (C28) |
| CBTRN02C | Post daily transactions; reject invalid ones ([L5](../app/cbl/CBTRN02C.cbl#L5)) | DALYTRAN: R; TRANFILE: W; XREFFILE: R; DALYREJS: W; ACCTFILE: U; TCATBALF: R/W/U ([L29-L61](../app/cbl/CBTRN02C.cbl#L29-L61), [L238-L329](../app/cbl/CBTRN02C.cbl#L238-L329)) | – | POSTTRAN |
| CBTRN03C | Print transaction detail report ([L5](../app/cbl/CBTRN03C.cbl#L5)) | TRANFILE, CARDXREF, TRANTYPE, TRANCATG, DATEPARM: R; TRANREPT: W ([L29-L57](../app/cbl/CBTRN03C.cbl#L29-L57)) | – | TRANREPT job and PROC |
| CBSTM03A | Print account statements ([L8](../app/cbl/CBSTM03A.CBL#L8)) | STMTFILE, HTMLFILE: W ([L39-L40](../app/cbl/CBSTM03A.CBL#L39-L40), [L293](../app/cbl/CBSTM03A.CBL#L293)) | `CBSTM03B` for all input I/O (13 call sites, e.g. [L351](../app/cbl/CBSTM03A.CBL#L351)) | CREASTMT |
| CBSTM03B | File I/O subroutine for CBSTM03A ([L8](../app/cbl/CBSTM03B.CBL#L8)) | TRNXFILE, XREFFILE: R sequential; CUSTFILE, ACCTFILE: R random ([L31-L53](../app/cbl/CBSTM03B.CBL#L31-L53)) | – | Called by CBSTM03A |
| CBEXPORT | Export customer data for branch migration ([L8](../app/cbl/CBEXPORT.cbl#L8)) | CUSTFILE, ACCTFILE, XREFFILE, TRANSACT, CARDFILE: R; EXPFILE: W ([L35-L69](../app/cbl/CBEXPORT.cbl#L35-L69)) | – | CBEXPORT |
| CBIMPORT | Import branch-migration export ([L8](../app/cbl/CBIMPORT.cbl#L8)) | EXPFILE: R; CUSTOUT, ACCTOUT, XREFOUT, TRNXOUT, CARDOUT, ERROUT: W ([L37-L71](../app/cbl/CBIMPORT.cbl#L37-L71)) | – | CBIMPORT |
| COBSWAIT | Wait for N centiseconds ([L5](../app/cbl/COBSWAIT.cbl#L5)) | none | `MVSWAIT` (Assembler) ([L38](../app/cbl/COBSWAIT.cbl#L38)) | WAITSTEP |
| CSUTLDTC | Date validation subprogram (no header) | none | `CEEDAYS` (LE service) ([L116](../app/cbl/CSUTLDTC.cbl#L116)) | Called by COTRN02C, CORPT00C, COACTUPC |

All 12 `CB*` programs plus COBSWAIT and CSUTLDTC: no `EXEC CICS` (C2).

### 2.3 Code-style variation (counted)

| Style marker | Programs | Evidence |
|---|---|---|
| `GO TO` used | COACTUPC 51, COCRDUPC 21, COCRDLIC 16, CBSTM03A 15, CBSTM03B 13, COACTVWC 9, COCRDSLC 9, CORPT00C 1; all others 0 (C29) | Two families: the `COACT*`/`COCRD*` programs use `LIT-*` constants and `GO TO`, e.g. [COACTUPC.cbl:533-582](../app/cbl/COACTUPC.cbl#L533-L582). The `COUSR*`/`COTRN*`/`COBIL*` programs use `WS-PGMNAME`/`WS-TRANID` and no `GO TO`, e.g. [COUSR01C.cbl:36-39](../app/cbl/COUSR01C.cbl#L36-L39) |
| `ALTER` (self-modifying GO TO) | CBSTM03A | [CBSTM03A.CBL:300-306](../app/cbl/CBSTM03A.CBL#L300-L306) |
| Sequence numbers in cols 1–6 | CBACT01C, COADM02Y | [CBACT01C.cbl:2](../app/cbl/CBACT01C.cbl#L2), [COADM02Y.cpy:22](../app/cpy/COADM02Y.cpy#L22) |

## 3. Data files

### 3.1 VSAM KSDS masters

| Dataset (`AWS.M2.CARDDEMO.` prefix) | CICS FILE | Record copybook | Rec len | Primary key | Alternate index | Programs (mode) | Sample data |
|---|---|---|---|---|---|---|---|
| ACCTDATA.VSAM.KSDS | ACCTDAT ([CSD:1-2](../app/csd/CARDDEMO.CSD#L1-L2)) | `CVACT01Y` `ACCOUNT-RECORD` ([L4-L5](../app/cpy/CVACT01Y.cpy#L4-L5)) | 300 | `ACCT-ID` 9(11), KEYS(11 0) ([ACCTFILE.jcl:36-41](../app/jcl/ACCTFILE.jcl#L36-L41)) | – | COACTVWC R, COACTUPC U, COBIL00C U, CBACT01C R, CBACT04C U, CBTRN01C R, CBTRN02C U, CBEXPORT R, CBSTM03B R | acctdata.txt (50) |
| CARDDATA.VSAM.KSDS | CARDDAT ([CSD:25-26](../app/csd/CARDDEMO.CSD#L25-L26)) | `CVACT02Y` `CARD-RECORD` ([L4-L5](../app/cpy/CVACT02Y.cpy#L4-L5)) | 150 | `CARD-NUM` X(16), KEYS(16 0) ([CARDFILE.jcl:50-55](../app/jcl/CARDFILE.jcl#L50-L55)) | KEYS(11 16) non-unique = `CARD-ACCT-ID`; path → CICS `CARDAIX` ([CARDFILE.jcl:83-101](../app/jcl/CARDFILE.jcl#L83-L101), [CSD:13-14](../app/csd/CARDDEMO.CSD#L13-L14)) | COCRDLIC B, COCRDSLC R, COCRDUPC U, CBACT02C R, CBTRN01C R, CBEXPORT R | carddata.txt (50) |
| CARDXREF.VSAM.KSDS | CCXREF ([CSD:37-39](../app/csd/CARDDEMO.CSD#L37-L39)) | `CVACT03Y` `CARD-XREF-RECORD` ([L4-L7](../app/cpy/CVACT03Y.cpy#L4-L7)) | 50 | `XREF-CARD-NUM` X(16), KEYS(16 0) ([XREFFILE.jcl:39-44](../app/jcl/XREFFILE.jcl#L39-L44)) | KEYS(11,25) non-unique = `XREF-ACCT-ID`; path → CICS `CXACAIX` ([XREFFILE.jcl:72-91](../app/jcl/XREFFILE.jcl#L72-L91), [CSD:63-65](../app/csd/CARDDEMO.CSD#L63-L65)) | COACTVWC R, COACTUPC R, COBIL00C R, COTRN02C R, CBACT03C R, CBACT04C R, CBTRN01C R, CBTRN02C R, CBTRN03C R, CBEXPORT R, CBSTM03B R | cardxref.txt (50) |
| CUSTDATA.VSAM.KSDS | CUSTDAT ([CSD:50-52](../app/csd/CARDDEMO.CSD#L50-L52)) | `CVCUS01Y` `CUSTOMER-RECORD` ([L4-L5](../app/cpy/CVCUS01Y.cpy#L4-L5)); CBSTM03A uses duplicate `CUSTREC` | 500 | `CUST-ID` 9(9), KEYS(9 0) ([CUSTFILE.jcl:46-51](../app/jcl/CUSTFILE.jcl#L46-L51)) | – | COACTVWC R, COACTUPC U, CBCUS01C R, CBTRN01C R, CBEXPORT R, CBSTM03B R | custdata.txt (50) |
| TRANSACT.VSAM.KSDS | TRANSACT ([CSD:76-77](../app/csd/CARDDEMO.CSD#L76-L77)) | `CVTRA05Y` `TRAN-RECORD` ([L4-L18](../app/cpy/CVTRA05Y.cpy#L4-L18)) | 350 | `TRAN-ID` X(16), KEYS(16 0) ([TRANFILE.jcl:49-54](../app/jcl/TRANFILE.jcl#L49-L54)) | KEYS(26 304) non-unique = `TRAN-PROC-TS` ([TRANIDX.jcl:25-30](../app/jcl/TRANIDX.jcl#L25-L30)); no CICS file and no program uses it | COTRN00C B, COTRN01C R, COTRN02C B/W, COBIL00C B/W, CBTRN01C R, CBTRN02C W, CBEXPORT R | Loaded from `DALYTRAN.PS.INIT` ([TRANFILE.jcl:67-72](../app/jcl/TRANFILE.jcl#L67-L72)) |
| TCATBALF.VSAM.KSDS | – | `CVTRA01Y` `TRAN-CAT-BAL-RECORD` ([L4-L9](../app/cpy/CVTRA01Y.cpy#L4-L9)) | 50 | acct(11)+type(2)+cat(4), KEYS(17 0) ([TCATBALF.jcl:36-41](../app/jcl/TCATBALF.jcl#L36-L41)) | – | CBTRN02C R/W/U, CBACT04C R | tcatbal.txt (50, all balances 0, C23) |
| DISCGRP.VSAM.KSDS | – | `CVTRA02Y` `DIS-GROUP-RECORD` ([L4-L9](../app/cpy/CVTRA02Y.cpy#L4-L9)) | 50 | group(10)+type(2)+cat(4), KEYS(16 0) ([DISCGRP.jcl:36-41](../app/jcl/DISCGRP.jcl#L36-L41)) | – | CBACT04C R | discgrp.txt (51; 17 `DEFAULT` rows, C24) |
| TRANTYPE.VSAM.KSDS | – | `CVTRA03Y` `TRAN-TYPE-RECORD` ([L4-L6](../app/cpy/CVTRA03Y.cpy#L4-L6)) | 60 | `TRAN-TYPE` X(2), KEYS(2 0) ([TRANTYPE.jcl:36-41](../app/jcl/TRANTYPE.jcl#L36-L41)) | – | CBTRN03C R | trantype.txt (7) |
| TRANCATG.VSAM.KSDS | – | `CVTRA04Y` `TRAN-CAT-RECORD` ([L4-L8](../app/cpy/CVTRA04Y.cpy#L4-L8)) | 60 | type(2)+cat(4), KEYS(6 0) ([TRANCATG.jcl:36-41](../app/jcl/TRANCATG.jcl#L36-L41)) | – | CBTRN03C R | trancatg.txt (18) |
| USRSEC.VSAM.KSDS | USRSEC ([CSD:88-89](../app/csd/CARDDEMO.CSD#L88-L89)) | `CSUSR01Y` `SEC-USER-DATA` ([L17-L23](../app/cpy/CSUSR01Y.cpy#L17-L23)) | 80 | `SEC-USR-ID` X(8), KEYS(8,0) ([DUSRSECJ.jcl:64-66](../app/jcl/DUSRSECJ.jcl#L64-L66)) | – | COSGN00C R, COUSR00C B, COUSR01C W, COUSR02C U, COUSR03C D | EBCDIC only; DUSRSECJ loads inline records ([DUSRSECJ.jcl:32-46](../app/jcl/DUSRSECJ.jcl#L32-L46)) |
| TRXFL.VSAM.KSDS (work) | – | `COSTM01` `TRNX-RECORD` ([L20-L23](../app/cpy/COSTM01.CPY#L20-L23)) | 350 | card(16)+tran-id(16), KEYS(32 0) ([CREASTMT.JCL:29-32](../app/jcl/CREASTMT.JCL#L29-L32)) | – | CBSTM03B R | Built by CREASTMT sort |
| EXPORT.DATA | – | `CVEXPORT` `EXPORT-RECORD` ([L9-L19](../app/cpy/CVEXPORT.cpy#L9-L19)) | 500 | KEYS(4 28) ([CBEXPORT.jcl:30-33](../app/jcl/CBEXPORT.jcl#L30-L33)). See Open Question 4 | – | CBEXPORT W, CBIMPORT R | EXPORT.DATA.PS (EBCDIC) |

Mapping rule: online programs reach datasets through CSD `DSNAME`s. Batch programs reach them through the DD statements of the job that runs them (§4.1). Exception: no job runs `CBTRN01C`, so its dataset mapping is Inference (Med), based on its DD names matching the ones POSTTRAN and the READ* jobs use.

Record lengths are the `RECORDSIZE` values in the cited IDCAMS `DEFINE` and match the record-length comment in each `CV*` copybook (C30). `CSUSR01Y` and `COSTM01` have no such comment; `CSUSR01Y` fields sum to 80 ([L18-L23](../app/cpy/CSUSR01Y.cpy#L18-L23)).

### 3.2 Sequential and GDG work files

| Dataset (`AWS.M2.CARDDEMO.` prefix) | Layout | Written by | Read by |
|---|---|---|---|
| DALYTRAN.PS | `CVTRA06Y` `DALYTRAN-RECORD`, 350 bytes ([L4](../app/cpy/CVTRA06Y.cpy#L4)) | external feed (UNKNOWN) | CBTRN02C via POSTTRAN ([POSTTRAN.jcl:30-31](../app/jcl/POSTTRAN.jcl#L30-L31)); sample dailytran.txt (300 records, C21) |
| DALYREJS(+1) | 350-byte transaction + 80-byte trailer ([CBTRN02C.cbl:176-178](../app/cbl/CBTRN02C.cbl#L176-L178)) | CBTRN02C ([POSTTRAN.jcl:34-38](../app/jcl/POSTTRAN.jcl#L34-L38)) | none found |
| SYSTRAN(+1) | `TRAN-RECORD` | CBACT04C ([INTCALC.jcl:37-41](../app/jcl/INTCALC.jcl#L37-L41)) | COMBTRAN sort ([COMBTRAN.jcl:23-26](../app/jcl/COMBTRAN.jcl#L23-L26)) |
| TRANSACT.BKUP(+1) | `TRAN-RECORD` | REPROC in TRANBKP / TRANREPT | COMBTRAN, TRANREPT sort |
| TRANSACT.COMBINED(+1) | `TRAN-RECORD` | COMBTRAN sort ([COMBTRAN.jcl:30-37](../app/jcl/COMBTRAN.jcl#L30-L37)) | COMBTRAN REPRO into TRANSACT KSDS ([COMBTRAN.jcl:41-48](../app/jcl/COMBTRAN.jcl#L41-L48)) |
| TRANSACT.DALY(+1) | `TRAN-RECORD`, filtered by date | TRANREPT sort ([TRANREPT.jcl:46-55](../app/jcl/TRANREPT.jcl#L46-L55)) | CBTRN03C |
| TRANREPT(+1) | `CVTRA07Y` report lines | CBTRN03C | – |
| STATEMNT.PS / STATEMNT.HTML | statement text / HTML | CBSTM03A ([CREASTMT.JCL:87-96](../app/jcl/CREASTMT.JCL#L87-L96)) | TXT2PDF1 reads `STATEMNT.PS` (not `.HTML`) as `INDD` and passes it to the `%TXT2PDF` exec with output `STATEMNT.PS.PDF` ([TXT2PDF1.JCL:33-39](../app/jcl/TXT2PDF1.JCL#L33-L39)). The exec library `AWS.M2.LBD.TXT2PDF.EXEC` is not in the repo ([TXT2PDF1.JCL:31](../app/jcl/TXT2PDF1.JCL#L31), C49) |
| ACCTDATA.PSCOMP / ARRYPS / VBPS | CBACT01C output formats | CBACT01C ([READACCT.jcl:37-48](../app/jcl/READACCT.jcl#L37-L48)) | – |
| *.IMPORT, IMPORT.ERRORS | `CVEXPORT` targets | CBIMPORT ([CBIMPORT.jcl:33-57](../app/jcl/CBIMPORT.jcl#L33-L57)) | – |
| Seed files ACCTDATA.PS, CARDDATA.PS, CUSTDATA.PS, CARDXREF.PS, DISCGRP.PS, TCATBALF.PS, TRANCATG.PS, TRANTYPE.PS | same record as the matching KSDS (§3.1) | no job writes them; the EBCDIC sample files have these names | IDCAMS `REPRO` into the KSDS: [ACCTFILE.jcl:56-57](../app/jcl/ACCTFILE.jcl#L56-L57), [CARDFILE.jcl:70-71](../app/jcl/CARDFILE.jcl#L70-L71), [CUSTFILE.jcl:66-67](../app/jcl/CUSTFILE.jcl#L66-L67), [XREFFILE.jcl:59-60](../app/jcl/XREFFILE.jcl#L59-L60), [DISCGRP.jcl:56-57](../app/jcl/DISCGRP.jcl#L56-L57), [TCATBALF.jcl:56-57](../app/jcl/TCATBALF.jcl#L56-L57), [TRANCATG.jcl:56-57](../app/jcl/TRANCATG.jcl#L56-L57), [TRANTYPE.jcl:56-57](../app/jcl/TRANTYPE.jcl#L56-L57) |
| TCATBALF.BKUP(+1) | `TRAN-CAT-BAL-RECORD` | REPROC in PRTCATBL ([PRTCATBL.jcl:29-39](../app/jcl/PRTCATBL.jcl#L29-L39)) | PRTCATBL sort ([PRTCATBL.jcl:43-45](../app/jcl/PRTCATBL.jcl#L43-L45)) |
| TCATBALF.REPT | sorted category-balance report | PRTCATBL sort ([PRTCATBL.jcl:43-63](../app/jcl/PRTCATBL.jcl#L43-L63)); deleted at the start of each run ([PRTCATBL.jcl:21-25](../app/jcl/PRTCATBL.jcl#L21-L25)) | – |
| TRANTYPE.BKUP(+1), TRANCATG.PS.BKUP(+1), DISCGRP.BKUP(+1) | copies of the seed files | IEBGENER in DEFGDGD ([DEFGDGD.jcl:36-40](../app/jcl/DEFGDGD.jcl#L36-L40), [:59-63](../app/jcl/DEFGDGD.jcl#L59-L63), [:82-86](../app/jcl/DEFGDGD.jcl#L82-L86)) | none found (C42) |

## 4. JCL jobs

Only jobs that run an application program or move application data between programs are expanded. The rest are listed by function in §4.2.

### 4.1 Jobs that run application programs

| Job | Steps (program) | DD → dataset (`AWS.M2.CARDDEMO.` prefix) |
|---|---|---|
| POSTTRAN | STEP15 (CBTRN02C) ([L23](../app/jcl/POSTTRAN.jcl#L23)) | TRANFILE→TRANSACT.VSAM.KSDS, DALYTRAN→DALYTRAN.PS, XREFFILE→CARDXREF.VSAM.KSDS, DALYREJS→DALYREJS(+1), ACCTFILE→ACCTDATA.VSAM.KSDS, TCATBALF→TCATBALF.VSAM.KSDS ([L28-L42](../app/jcl/POSTTRAN.jcl#L28-L42)) |
| INTCALC | STEP15 (CBACT04C, `PARM='2022071800'`) ([L22](../app/jcl/INTCALC.jcl#L22)) | TCATBALF→TCATBALF.VSAM.KSDS, XREFFILE→CARDXREF.VSAM.KSDS, XREFFIL1→CARDXREF.VSAM.AIX.PATH, ACCTFILE→ACCTDATA.VSAM.KSDS, DISCGRP→DISCGRP.VSAM.KSDS, TRANSACT→SYSTRAN(+1) ([L27-L41](../app/jcl/INTCALC.jcl#L27-L41)) |
| TRANREPT | STEP05R (REPROC: TRANSACT KSDS→TRANSACT.BKUP(+1)); STEP05R (SORT, filter on `TRAN-PROC-DT`); STEP10R (CBTRN03C) ([L23-L59](../app/jcl/TRANREPT.jcl#L23-L59)) | TRANFILE→TRANSACT.DALY(+1), CARDXREF→CARDXREF.VSAM.KSDS, TRANTYPE→TRANTYPE.VSAM.KSDS, TRANCATG→TRANCATG.VSAM.KSDS, DATEPARM→DATEPARM, TRANREPT→TRANREPT(+1) ([L65-L80](../app/jcl/TRANREPT.jcl#L65-L80)). `proc/TRANREPT.prc` holds the same three steps ([L21-L58](../app/proc/TRANREPT.prc#L21-L58)) |
| CREASTMT | DELDEF01 (IDCAMS define TRXFL KSDS); STEP010 (SORT by card+tran-id); STEP020 (IDCAMS REPRO); STEP030 (IEFBR14 delete old outputs); STEP040 (CBSTM03A) ([L22-L79](../app/jcl/CREASTMT.JCL#L22-L79)) | SORTIN→TRANSACT.VSAM.KSDS, SORTOUT→TRXFL.SEQ ([L45-L48](../app/jcl/CREASTMT.JCL#L45-L48)); TRNXFILE→TRXFL.VSAM.KSDS, XREFFILE→CARDXREF.VSAM.KSDS, ACCTFILE→ACCTDATA.VSAM.KSDS, CUSTFILE→CUSTDATA.VSAM.KSDS, STMTFILE→STATEMNT.PS, HTMLFILE→STATEMNT.HTML ([L83-L96](../app/jcl/CREASTMT.JCL#L83-L96)) |
| READACCT | PREDEL (IEFBR14); STEP05 (CBACT01C) ([L22-L32](../app/jcl/READACCT.jcl#L22-L32)) | ACCTFILE→ACCTDATA.VSAM.KSDS, OUTFILE→ACCTDATA.PSCOMP, ARRYFILE→ACCTDATA.ARRYPS, VBRCFILE→ACCTDATA.VBPS ([L35-L48](../app/jcl/READACCT.jcl#L35-L48)) |
| READCARD | STEP05 (CBACT02C) ([L22](../app/jcl/READCARD.jcl#L22)) | CARDFILE→CARDDATA.VSAM.KSDS ([L25-L26](../app/jcl/READCARD.jcl#L25-L26)) |
| READCUST | STEP05 (CBCUS01C) ([L21](../app/jcl/READCUST.jcl#L21)) | CUSTFILE→CUSTDATA.VSAM.KSDS ([L24-L25](../app/jcl/READCUST.jcl#L24-L25)) |
| READXREF | STEP05 (CBACT03C) ([L22](../app/jcl/READXREF.jcl#L22)) | XREFFILE→CARDXREF.VSAM.KSDS ([L25-L26](../app/jcl/READXREF.jcl#L25-L26)) |
| CBEXPORT | STEP01 (IDCAMS define EXPORT.DATA); STEP02 (CBEXPORT) ([L24-L43](../app/jcl/CBEXPORT.jcl#L24-L43)) | CUSTFILE, ACCTFILE, XREFFILE, TRANSACT, CARDFILE→the five KSDS masters; EXPFILE→EXPORT.DATA ([L49-L63](../app/jcl/CBEXPORT.jcl#L49-L63)) |
| CBIMPORT | STEP01 (CBIMPORT) ([L22](../app/jcl/CBIMPORT.jcl#L22)) | EXPFILE→EXPORT.DATA; CUSTOUT, ACCTOUT, XREFOUT, TRNXOUT→*.IMPORT; ERROUT→IMPORT.ERRORS ([L28-L57](../app/jcl/CBIMPORT.jcl#L28-L57)). No `CARDOUT` DD. See Open Question 3 |
| WAITSTEP | WAIT (COBSWAIT) ([L22](../app/jcl/WAITSTEP.jcl#L22)) | SYSIN inline (wait time) |

### 4.2 Utility jobs (no application program)

| Function | Jobs | Evidence |
|---|---|---|
| Delete/define a KSDS and REPRO a PS file into it | ACCTFILE, CARDFILE, CUSTFILE, XREFFILE, DISCGRP, TCATBALF, TRANCATG, TRANTYPE, TRANFILE | e.g. [ACCTFILE.jcl:54-59](../app/jcl/ACCTFILE.jcl#L54-L59) |
| Define alternate index and path | CARDFILE, XREFFILE, TRANFILE, TRANIDX | [TRANIDX.jcl:25-43](../app/jcl/TRANIDX.jcl#L25-L43) |
| Back up TRANSACT, then delete and re-define it empty | TRANBKP | [TRANBKP.jcl:23-33](../app/jcl/TRANBKP.jcl#L23-L33), [L37-L62](../app/jcl/TRANBKP.jcl#L37-L62) |
| Merge backup + interest transactions, reload TRANSACT | COMBTRAN | [COMBTRAN.jcl:22-48](../app/jcl/COMBTRAN.jcl#L22-L48) |
| Copy TCATBALF to GDG and sort to a print file | PRTCATBL | [PRTCATBL.jcl:29-63](../app/jcl/PRTCATBL.jcl#L29-L63) |
| Close / open CICS files via SDSF `CEMT` | CLOSEFIL, OPENFIL (also first/last steps of CARDFILE, CUSTFILE, TRANFILE) | [CLOSEFIL.jcl:22-30](../app/jcl/CLOSEFIL.jcl#L22-L30) |
| Define GDG bases / empty datasets | DEFGDGB, DEFGDGD, DALYREJS, REPTFILE | [DEFGDGB.jcl:21-55](../app/jcl/DEFGDGB.jcl#L21-L55) |
| User security file load | DUSRSECJ | [DUSRSECJ.jcl:32-86](../app/jcl/DUSRSECJ.jcl#L32-L86) |
| Demos of other VSAM/dataset types and tools | ESDSRRDS, DEFCUST, INTRDRJ1, INTRDRJ2, FTPJCL, TXT2PDF1, CBADMCDJ (CSD update via `DFHCSDUP`) | [ESDSRRDS.jcl:65-102](../app/jcl/ESDSRRDS.jcl#L65-L102), [CBADMCDJ.jcl:27](../app/jcl/CBADMCDJ.jcl#L27) |

## 5. Open Questions

| # | Question | Evidence |
|---|---|---|
| 1 | CSD defines program `COCRDSEC` and transaction `CDV1` that runs it. No source for `COCRDSEC` exists in the repo. What is it? UNKNOWN. | [CSD:211](../app/csd/CARDDEMO.CSD#L211), [CSD:388-390](../app/csd/CARDDEMO.CSD#L388-L390); `grep -rn COCRDSEC app` finds only the CSD (C31) |
| 2 | `CBTRN01C` is not run by any JCL or scheduler and writes nothing. Is it dead code, or an earlier version of `CBTRN02C`? UNKNOWN. | C28; [CBTRN01C.cbl:254-345](../app/cbl/CBTRN01C.cbl#L254-L345) |
| 3 | `CBIMPORT` opens `CARDOUT` for output, but `CBIMPORT.jcl` has no `CARDOUT` DD. Does the job run cleanly? UNKNOWN. Inference (Med): the OPEN fails at run time. | [CBIMPORT.cbl:63](../app/cbl/CBIMPORT.cbl#L63), [CBIMPORT.cbl:233](../app/cbl/CBIMPORT.cbl#L233), [CBIMPORT.jcl:28-57](../app/jcl/CBIMPORT.jcl#L28-L57) |
| 4 | Export key offset: in `CVEXPORT`, `EXPORT-SEQUENCE-NUM` starts at byte offset 27 (1 + 26). IDCAMS defines KEYS(4 28). Also, `CBEXPORT` names that WORKING-STORAGE field as `RECORD KEY` while its FD record is `PIC X(500)`. Is this a defect? UNKNOWN. | [CVEXPORT.cpy:10-16](../app/cpy/CVEXPORT.cpy#L10-L16), [CBEXPORT.jcl:30-33](../app/jcl/CBEXPORT.jcl#L30-L33), [CBEXPORT.cbl:65-68](../app/cbl/CBEXPORT.cbl#L65-L68), [CBEXPORT.cbl:89-96](../app/cbl/CBEXPORT.cbl#L89-L96) |
| 5 | The two schedulers define different daily chains. CA-7 daily chain: CLOSEFIL→CBPAUP0J→POSTTRAN→WAITSTEP→OPENFIL. Control-M daily chain: CLOSEFIL→TRANBKP→WAITSTEP→OPENFIL; INTCALC appears only in the Control-M monthly chain. CA-7 also names `CLOSEFIL1`/`CLOSEFIL2`, which have no JCL member. Which schedule is authoritative? UNKNOWN. | [CardDemo.ca7:18-124](../app/scheduler/CardDemo.ca7#L18-L124), [CardDemo.ca7:216-217](../app/scheduler/CardDemo.ca7#L216-L217), [CardDemo.controlm:4-22](../app/scheduler/CardDemo.controlm#L4-L22), [CardDemo.controlm:65-89](../app/scheduler/CardDemo.controlm#L65-L89) |
| 6 | TRANBKP deletes and re-defines TRANSACT empty after backup. Only COMBTRAN reloads it, and in Control-M COMBTRAN is monthly. Is the online transaction file meant to be emptied daily? UNKNOWN. | [TRANBKP.jcl:37-62](../app/jcl/TRANBKP.jcl#L37-L62), [CardDemo.controlm:8-11](../app/scheduler/CardDemo.controlm#L8-L11), [CardDemo.controlm:75-78](../app/scheduler/CardDemo.controlm#L75-L78) |
| 7 | CLOSEFIL/OPENFIL handle 5 CICS files (TRANSACT, CCXREF, ACCTDAT, CXACAIX, USRSEC). They do not handle CARDDAT, CARDAIX or CUSTDAT. Intended? UNKNOWN. The README says CLOSEFIL runs `IEFBR14`; the JCL runs `SDSF`. | [CLOSEFIL.jcl:22-30](../app/jcl/CLOSEFIL.jcl#L22-L30), [README.md:313](../README.md#L313) |
| 8 | `COTRN02C` adds a transaction online without updating `ACCTDAT`. `COBIL00C` does update the balance. Is the online-added transaction meant to wait for batch posting? UNKNOWN. | [COTRN02C.cbl:40](../app/cbl/COTRN02C.cbl#L40), [COBIL00C.cbl:345-385](../app/cbl/COBIL00C.cbl#L345-L385) |
| 9 | INTCALC supplies `XREFFIL1` (AIX path), but CBACT04C has no `SELECT` for it. Inference (High): this follows IBM's rule for alternate-index path DD names: the base DD name plus `1` for the first path, with the base truncated on the right to keep 8 characters, so `XREFFILE` becomes `XREFFIL1` (Enterprise COBOL for z/OS 6.4 Programming Guide, SC27-8714-03, [p. 209](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=245)). IBM ties that DD to the `ALTERNATE RECORD KEY` clause, which CBACT04C declares ([CBACT04C.cbl:38](../app/cbl/CBACT04C.cbl#L38)); it also reads `XREF-FILE` by that key ([CBACT04C.cbl:394-395](../app/cbl/CBACT04C.cbl#L394-L395)). | [INTCALC.jcl:29-32](../app/jcl/INTCALC.jcl#L29-L32), [CBACT04C.cbl:34-38](../app/cbl/CBACT04C.cbl#L34-L38) |
| 10 | No sample input for `DATEPARM` (CBTRN03C) or for USRSEC in ASCII. Do they need to be created for parity tests? | C14 file list |

## 6. Day 2 recommendation: `CBTRN02C` (daily transaction posting, job POSTTRAN)

- **Self-contained batch, no CICS or screens.** Six files, all plain VSAM/sequential `SELECT`s ([CBTRN02C.cbl:29-61](../app/cbl/CBTRN02C.cbl#L29-L61)). No `EXEC CICS` (C2). One program and five data copybooks (C32). 731 lines (C33).
- **Real calculation and decision logic.** Overlimit test `CYC-CREDIT − CYC-DEBIT + AMT ≤ CREDIT-LIMIT` ([L403-L412](../app/cbl/CBTRN02C.cbl#L403-L412)). Expiry-date test ([L414-L419](../app/cbl/CBTRN02C.cbl#L414-L419)). Validation reason codes 100–103 decide post vs. reject ([L380-L420](../app/cbl/CBTRN02C.cbl#L380-L420), [L210-L216](../app/cbl/CBTRN02C.cbl#L210-L216)). Code 109 is set during posting, when the account REWRITE fails (after the category-balance update, before the TRANSACT write, [L440-L442](../app/cbl/CBTRN02C.cbl#L440-L442)), so it does not create a reject record ([L554-L558](../app/cbl/CBTRN02C.cbl#L554-L558)). Signed balance updates split into credit and debit cycle totals ([L545-L551](../app/cbl/CBTRN02C.cbl#L545-L551)). Create-or-update of category balances ([L503-L528](../app/cbl/CBTRN02C.cbl#L503-L528)).
- **Sample data covers every input.** dailytran.txt has 300 records (C21). All 50 distinct card numbers in it resolve in cardxref.txt (C22). acctdata.txt and tcatbal.txt exist (C14). Expected outputs (account balances, TCATBAL, rejects) can be computed and compared.
- **The core of the batch cycle.** The README calls POSTTRAN the "Core transaction processing job" ([README.md:225](../README.md#L225)). It is in the CA-7 daily chain ([CardDemo.ca7:70-72](../app/scheduler/CardDemo.ca7#L70-L72)).
- **Why not CBACT04C (interest), the more obvious "calculation" program:** its only input balances come from TCATBALF, and all 50 sample tcatbal.txt balances are zero (C23). Run alone on the sample data, it would compute zero interest everywhere. Inference (High): CBACT04C is a good Day 5–6 extension, run on the TCATBALF that CBTRN02C produces. Its fee routine is also an empty stub ([CBACT04C.cbl:518-520](../app/cbl/CBACT04C.cbl#L518-L520)).

---

## Appendix – Count commands

Run from the repo root. `! -name '.*'` excludes `.gitkeep` placeholders. Inside table cells, `\|` stands for a plain `|`.

| ID | Command | Result |
|---|---|---|
| C1 | `find app/cbl -type f ! -name '.*' -iname 'CO*' \| wc -l` | 18 |
| C2 | `grep -lE 'EXEC +CICS' app/cbl/* \| wc -l` | 17 |
| C3 | `find app/cbl -type f ! -name '.*' -iname 'CB*' \| wc -l` | 12 |
| C4 | `find app/cbl -type f ! -name '.*' ! -iname 'CO*' ! -iname 'CB*' \| wc -l` | 1 |
| C5 | `find app/cbl -type f ! -name '.*' \| wc -l` | 31 |
| C6 | `cat app/cbl/* \| wc -l` | 20650 |
| C7 | `find app/cpy -type f ! -name '.*' \| wc -l` | 30 |
| C8 | `find app/cpy-bms -type f ! -name '.*' \| wc -l` | 17 |
| C9 | `find app/bms -type f ! -name '.*' \| wc -l` | 17 |
| C10 | `find app/jcl -type f ! -name '.*' \| wc -l` | 38 |
| C11 | `find app/proc -type f ! -name '.*' \| wc -l` | 2 |
| C12 | `find app/asm -type f ! -name '.*' \| wc -l` | 2 |
| C13 | `find app/maclib -type f ! -name '.*' \| wc -l` | 2 |
| C14 | `find app/data/ASCII -type f ! -name '.*' \| wc -l` | 9 |
| C15 | `find app/data/EBCDIC -type f ! -name '.*' \| wc -l` | 13 |
| C16 | `grep -c 'DEFINE TRANSACTION' app/csd/CARDDEMO.CSD` | 18 |
| C17 | `grep -c 'DEFINE PROGRAM' app/csd/CARDDEMO.CSD` | 18 |
| C18 | `grep -c 'DEFINE FILE' app/csd/CARDDEMO.CSD` | 8 |
| C19 | `grep -c 'DEFINE MAPSET' app/csd/CARDDEMO.CSD` | 17 |
| C20 | `grep -hoE 'PGM=(CB\|CO)[A-Z0-9]+' app/jcl/* app/proc/* \| wc -l` | 12 |
| C21 | `wc -l < app/data/ASCII/dailytran.txt` | 300 |
| C22 | `comm -12 <(awk '{print substr($0,263,16)}' app/data/ASCII/dailytran.txt \| sort -u) <(cut -c1-16 app/data/ASCII/cardxref.txt \| sort -u) \| wc -l; awk '{print substr($0,263,16)}' app/data/ASCII/dailytran.txt \| sort -u \| wc -l` (found in cardxref; distinct in dailytran) | 50 of 50 |
| C23 | `cut -c18-28 app/data/ASCII/tcatbal.txt \| grep -c '^0000000000{$'` | 50 of 50 |
| C24 | `grep -c '^DEFAULT' app/data/ASCII/discgrp.txt` | 17 |
| C25 | `for d in app/app-authorization-ims-db2-mq app/app-transaction-type-db2 app/app-vsam-mq; do echo $d $(find $d -type f ! -name '.*' \| wc -l) $(find $d/cbl -type f ! -name '.*' \| wc -l) $(grep -lE 'EXEC +CICS' $d/cbl/* \| wc -l) $(find $d -path '*/bms/*' -type f ! -name '.*' \| wc -l) $(find $d -path '*/jcl/*' -type f ! -name '.*' \| wc -l) $(find $d -path '*/cpy/*' -type f ! -name '.*' \| wc -l); done` (files, COBOL, CICS, BMS, JCL, copybooks) | 40 8 4 2 5 9; 27 3 2 2 3 2; 4 2 2 0 0 0 (the §1.2 table) |
| C26 | `grep -rlE 'COPY +UNUSED1Y' app \| wc -l` | 0 |
| C27 | `grep -cE 'EXEC +CICS +LINK' app/cbl/* \| awk -F: '{s+=$2} END{print s}'; grep -nE '^ +LINK +PROGRAM' app/cbl/* \| wc -l` (the second part checks continuation lines) | 0; 0 |
| C28 | `grep -rln CBTRN01C app/jcl app/proc app/scheduler \| wc -l` | 0 |
| C29 | `grep -cE 'GO TO' app/cbl/* \| grep -v ':0$'; grep -cE 'GO TO' app/cbl/* \| grep -c ':0$'` | COACTUPC 51, COCRDUPC 21, COCRDLIC 16, CBSTM03A 15, CBSTM03B 13, COACTVWC 9, COCRDSLC 9, CORPT00C 1; 23 programs have none |
| C30 | `grep -nE 'RECLN\|Record Length' app/cpy/CV*.cpy; grep -hE 'RECLN\|Record Length' app/cpy/CV*.cpy \| wc -l` | 11 lines; values match §3.1 |
| C31 | `grep -rln COCRDSEC app \| wc -l` | 1 (CSD only) |
| C32 | `grep -cE '^ +COPY ' app/cbl/CBTRN02C.cbl` | 5 |
| C33 | `wc -l < app/cbl/CBTRN02C.cbl` | 731 |
| C36 | `grep -hoE 'EXEC +(PGM\|PROC)=[A-Z0-9$#@]+' app/jcl/* app/proc/* \| sed -E 's/EXEC +//' \| sort \| uniq -c \| sort -rn \| awk '{t+=$1; print} END{print "total", t}'` | 105 steps: IDCAMS 62, SDSF 8, IEBGENER 6, SORT 5, IEFBR14 5, PROC=REPROC 4, CBTRN03C 2, and 1 each for IKJEFT1B, FTP, DFHCSDUP, COBSWAIT, CBTRN02C, CBSTM03A, CBIMPORT, CBEXPORT, CBCUS01C, CBACT01C–04C |
| C37 | `grep -nE '9150\|PERFORM 9100' app/cbl/COCRDSLC.cbl` | 728 (`PERFORM 9100…`), 779 and 810 (the 9150 paragraph and its exit); no `PERFORM 9150` |
| C38 | `grep -oE 'DEFINE [A-Z]+' app/csd/CARDDEMO.CSD \| sort \| uniq -c` | FILE 8, LIBRARY 2, MAPSET 17, PROGRAM 18, TDQUEUE 1, TRANSACTION 18 |
| C39 | `find app/catlg app/ctl -type f ! -name '.*' \| xargs wc -l` | `LISTCAT.txt` 3,956 lines; `REPROCT.ctl` 15 lines |
| C40 | `grep -lE "COPY +'?COCOM01Y" app/cbl/* \| wc -l` | 17 |
| C41 | `cmp app/data/EBCDIC/AWS.M2.CARDDEMO.ACCDATA.PS app/data/EBCDIC/AWS.M2.CARDDEMO.ACCTDATA.PS && echo identical; grep -rl ACCDATA app \| wc -l` | identical; 0 |
| C42 | `grep -rlE 'TRANTYPE\.BKUP\|TRANCATG\.PS\.BKUP\|DISCGRP\.BKUP' app/jcl app/proc \| awk '{print} END{print NR, "file"}'` | 1 file: `app/jcl/DEFGDGD.jcl` |
| C43 | `for x in COACTVWC:LIT-CARDFILENAME COACTVWC:LIT-CARDFILENAME-ACCT-PATH COACTUPC:LIT-CARDFILENAME COACTUPC:LIT-CARDFILENAME-ACCT-PATH COCRDLIC:LIT-CARD-FILE-ACCT-PATH COCRDUPC:LIT-CARDFILENAME-ACCT-PATH CORPT00C:WS-TRANSACT-FILE; do grep -cE "${x#*:}([^-A-Z]\|$)" app/cbl/${x%%:*}.cbl; done` | 1 each (the declaration only) |
| C49 | `git ls-files \| grep -ic txt2pdf` (any tracked path containing TXT2PDF) | 1 (`app/jcl/TXT2PDF1.JCL` itself) |
