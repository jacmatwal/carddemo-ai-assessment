# 02 – Dependency Map (Day 1)

Diagrams of the base application (`app/`). Every edge cites its source in this doc or comes from a cited row in [01-inventory.md](01-inventory.md). Sources for the edges that are not obvious are listed under each diagram. Dashed edges/nodes are optional modules or inferences, as labelled.

## 1. Online screen flow (CICS)

All transfers are `EXEC CICS XCTL` (no `LINK` in the base programs). TransIDs come from the CSD.

```mermaid
flowchart TD
    SGN["COSGN00C<br/>CC00 Sign-on"]
    MEN["COMEN01C<br/>CM00 Main menu"]
    ADM["COADM01C<br/>CA00 Admin menu"]

    SGN -->|user type A| ADM
    SGN -->|user type U| MEN

    subgraph Regular user options - COMEN02Y
        AVW["COACTVWC<br/>CAVW Account view"]
        AUP["COACTUPC<br/>CAUP Account update"]
        CLI["COCRDLIC<br/>CCLI Card list"]
        CSL["COCRDSLC<br/>CCDL Card detail"]
        CUP["COCRDUPC<br/>CCUP Card update"]
        TLI["COTRN00C<br/>CT00 Txn list"]
        TVW["COTRN01C<br/>CT01 Txn view"]
        TAD["COTRN02C<br/>CT02 Txn add"]
        RPT["CORPT00C<br/>CR00 Reports"]
        BIL["COBIL00C<br/>CB00 Bill pay"]
    end
    PAU["COPAUS0C<br/>optional IMS/DB2/MQ module"]

    MEN -->|1| AVW
    MEN -->|2| AUP
    MEN -->|3| CLI
    MEN -->|4| CSL
    MEN -->|5| CUP
    MEN -->|6| TLI
    MEN -->|7| TVW
    MEN -->|8| TAD
    MEN -->|9| RPT
    MEN -->|10| BIL
    MEN -.->|11, only if INQUIRE PROGRAM succeeds| PAU

    CLI -->|S select| CSL
    CLI -->|U select| CUP
    TLI -->|select| TVW

    subgraph Admin options - COADM02Y
        UL["COUSR00C<br/>CU00 User list"]
        UA["COUSR01C<br/>CU01 User add"]
        UU["COUSR02C<br/>CU02 User update"]
        UD["COUSR03C<br/>CU03 User delete"]
    end
    TTL["COTRTLIC / COTRTUPC<br/>optional DB2 module"]

    ADM -->|1| UL
    ADM -->|2| UA
    ADM -->|3| UU
    ADM -->|4| UD
    ADM -.->|5, 6| TTL
    UL -->|U select| UU
    UL -->|D select| UD

    RPT -.->|WRITEQ TD JOBS: JCL runs PROC TRANREPT| BATCH[["Batch: TRANREPT / CBTRN03C"]]
```

Return paths are left out of the diagram to keep it readable. They are all `XCTL` too:

| Program | PF3 goes to | Other back paths | Source |
|---|---|---|---|
| COMEN01C, COADM01C | COSGN00C | | [COMEN01C.cbl:96-97](../app/cbl/COMEN01C.cbl#L96-L97), [COADM01C.cbl:100-101](../app/cbl/COADM01C.cbl#L100-L101) |
| COTRN00C, CORPT00C, COCRDLIC | COMEN01C | | [COTRN00C.cbl:122-123](../app/cbl/COTRN00C.cbl#L122-L123), [CORPT00C.cbl:187-188](../app/cbl/CORPT00C.cbl#L187-L188), [COCRDLIC.cbl:384-403](../app/cbl/COCRDLIC.cbl#L384-L403) (PF3 tested together with `CDEMO-FROM-PROGRAM = LIT-THISPGM`; `LIT-MENUPGM` = `'COMEN01C'`, [COCRDLIC.cbl:187-188](../app/cbl/COCRDLIC.cbl#L187-L188)) |
| COUSR00C, COUSR01C | COADM01C | | [COUSR00C.cbl:125-126](../app/cbl/COUSR00C.cbl#L125-L126), [COUSR01C.cbl:93-94](../app/cbl/COUSR01C.cbl#L93-L94) |
| COACTVWC, COACTUPC, COCRDSLC, COCRDUPC | `CDEMO-FROM-PROGRAM` if set, else `LIT-MENUPGM` (`'COMEN01C'`) | COCRDUPC: same path, without a key, after an update succeeds or fails when `CDEMO-LAST-MAPSET` = `LIT-CCLISTMAPSET` | [COACTVWC.cbl:334-338](../app/cbl/COACTVWC.cbl#L334-L338), [COACTUPC.cbl:937-941](../app/cbl/COACTUPC.cbl#L937-L941), [COCRDSLC.cbl:316-320](../app/cbl/COCRDSLC.cbl#L316-L320), [COCRDUPC.cbl:435-453](../app/cbl/COCRDUPC.cbl#L435-L453); value e.g. [COACTVWC.cbl:168-169](../app/cbl/COACTVWC.cbl#L168-L169) |
| COTRN01C, COTRN02C, COBIL00C | `CDEMO-FROM-PROGRAM` if set, else COMEN01C | COTRN01C: PF5 → COTRN00C | [COTRN01C.cbl:115-122](../app/cbl/COTRN01C.cbl#L115-L122), [COTRN01C.cbl:125-127](../app/cbl/COTRN01C.cbl#L125-L127), [COTRN02C.cbl:136-143](../app/cbl/COTRN02C.cbl#L136-L143), [COBIL00C.cbl:128-135](../app/cbl/COBIL00C.cbl#L128-L135) |
| COUSR02C, COUSR03C | `CDEMO-FROM-PROGRAM` if set, else COADM01C | PF12 → COADM01C | [COUSR02C.cbl:111-119](../app/cbl/COUSR02C.cbl#L111-L119), [COUSR02C.cbl:124-126](../app/cbl/COUSR02C.cbl#L124-L126), [COUSR03C.cbl:111-118](../app/cbl/COUSR03C.cbl#L111-L118), [COUSR03C.cbl:123-125](../app/cbl/COUSR03C.cbl#L123-L125) |

In the last three rows, PF3 returns to whichever program name `CDEMO-FROM-PROGRAM` holds, for example a list program, and falls back to the menu only when it is blank. COUSR02C also performs `UPDATE-USER-INFO` before it leaves on PF3 ([COUSR02C.cbl:112](../app/cbl/COUSR02C.cbl#L112)).

Sources:

| Edge | Citation |
|---|---|
| Sign-on branches on user type (`A` = admin, `U` = user) | [COSGN00C.cbl:230-240](../app/cbl/COSGN00C.cbl#L230-L240), [COCOM01Y.cpy:26-28](../app/cpy/COCOM01Y.cpy#L26-L28) |
| Menu options 1–11 → programs | [COMEN02Y.cpy:25-90](../app/cpy/COMEN02Y.cpy#L25-L90) |
| Option 11 guarded by `INQUIRE PROGRAM` | [COMEN01C.cbl:146-165](../app/cbl/COMEN01C.cbl#L146-L165) |
| Admin options 1–6 → programs | [COADM02Y.cpy:26-53](../app/cpy/COADM02Y.cpy#L26-L53) |
| Card list → detail / update | [COCRDLIC.cbl:519-569](../app/cbl/COCRDLIC.cbl#L519-L569) |
| Txn list → view | [COTRN00C.cbl:188-194](../app/cbl/COTRN00C.cbl#L188-L194) |
| User list → update / delete | [COUSR00C.cbl:192](../app/cbl/COUSR00C.cbl#L192), [COUSR00C.cbl:202](../app/cbl/COUSR00C.cbl#L202) |
| Report request → batch via TD queue | [CORPT00C.cbl:94](../app/cbl/CORPT00C.cbl#L94), [CORPT00C.cbl:517-522](../app/cbl/CORPT00C.cbl#L517-L522) |

Not shown: CSD transaction `CDV1` → `COCRDSEC` has no source and no caller (Open Question 1 in 01-inventory).

## 2. Batch job chain

### 2.1 Data flow between jobs

Edges are datasets passed from one job to the next (DD statements in the cited JCL). `(+1)` / `(0)` are GDG generations.

```mermaid
flowchart LR
    DT[/DALYTRAN.PS/] --> POSTTRAN
    POSTTRAN["POSTTRAN<br/>CBTRN02C"] -->|W| TRN[(TRANSACT KSDS)]
    POSTTRAN -->|U| ACC[(ACCTDATA KSDS)]
    POSTTRAN -->|R/W/U| TCB[(TCATBALF KSDS)]
    POSTTRAN -->|W| REJ[/DALYREJS +1/]

    TCB --> INTCALC["INTCALC<br/>CBACT04C"]
    DG[(DISCGRP KSDS)] --> INTCALC
    INTCALC -->|U| ACC
    INTCALC -->|W| SYS[/SYSTRAN +1/]

    TRN --> TRANBKP["TRANBKP<br/>REPROC + IDCAMS"]
    TRANBKP --> BK[/TRANSACT.BKUP +1/]
    TRANBKP -->|delete + define empty| TRN

    BK --> COMBTRAN["COMBTRAN<br/>SORT + REPRO"]
    SYS --> COMBTRAN
    COMBTRAN -->|REPRO reload| TRN

    TRN --> CREASTMT["CREASTMT<br/>SORT + CBSTM03A/B"]
    CREASTMT --> ST[/STATEMNT.PS + .HTML/]
    ST -->|reads .PS only| TXT2PDF1["TXT2PDF1<br/>IKJEFT1B + TXT2PDF exec"]
    TXT2PDF1 --> PDF[/STATEMNT.PS.PDF/]

    TRN --> TRANREPT["TRANREPT<br/>REPROC + SORT + CBTRN03C"]
    TRANREPT --> RP[/TRANREPT +1/]
    TRANREPT --> BK
    TTC[(TRANTYPE + TRANCATG KSDS)] --> TRANREPT

    SEED[/Seed PS files/] --> RELOAD["TCATBALF, DISCGRP, TRANTYPE, TRANCATG jobs<br/>IDCAMS delete + define + REPRO"]
    RELOAD -->|replace| TCB
    RELOAD -->|replace| DG
    RELOAD -->|replace| TTC
    TCB --> PRTCATBL["PRTCATBL<br/>REPROC + SORT"]
```

Sources: POSTTRAN DDs [POSTTRAN.jcl:28-42](../app/jcl/POSTTRAN.jcl#L28-L42); INTCALC DDs [INTCALC.jcl:27-41](../app/jcl/INTCALC.jcl#L27-L41); TRANBKP [TRANBKP.jcl:23-62](../app/jcl/TRANBKP.jcl#L23-L62); COMBTRAN [COMBTRAN.jcl:22-48](../app/jcl/COMBTRAN.jcl#L22-L48); CREASTMT [CREASTMT.JCL:44-96](../app/jcl/CREASTMT.JCL#L44-L96); TRANREPT [TRANREPT.jcl:23-80](../app/jcl/TRANREPT.jcl#L23-L80); PRTCATBL [PRTCATBL.jcl:29-63](../app/jcl/PRTCATBL.jcl#L29-L63); TXT2PDF1 [TXT2PDF1.JCL:24](../app/jcl/TXT2PDF1.JCL#L24), [TXT2PDF1.JCL:33-39](../app/jcl/TXT2PDF1.JCL#L33-L39); TRANREPT backup step [TRANREPT.jcl:23-33](../app/jcl/TRANREPT.jcl#L23-L33) and the same step in the PROC that CORPT00C submits [TRANREPT.prc:21-31](../app/proc/TRANREPT.prc#L21-L31); reload jobs [TCATBALF.jcl:25-61](../app/jcl/TCATBALF.jcl#L25-L61), [DISCGRP.jcl:25-61](../app/jcl/DISCGRP.jcl#L25-L61), [TRANTYPE.jcl:25-61](../app/jcl/TRANTYPE.jcl#L25-L61), [TRANCATG.jcl:25-61](../app/jcl/TRANCATG.jcl#L25-L61) (each: `DELETE` L25, `DEFINE CLUSTER` L36, seed PS input L56-57, `REPRO` L61).

Fact from the data flow: CBACT04C rewrites `ACCTDATA`, but its interest transactions go to `SYSTRAN(+1)`, not to `TRANSACT`. They reach `TRANSACT` only when COMBTRAN runs ([INTCALC.jcl:37-41](../app/jcl/INTCALC.jcl#L37-L41), [COMBTRAN.jcl:23-26](../app/jcl/COMBTRAN.jcl#L23-L26)).

Fact: TRANBKP and TRANREPT both write a new `TRANSACT.BKUP(+1)` generation, and COMBTRAN reads `TRANSACT.BKUP(0)` (sources above). Inference (High): `(0)` is the newest generation when COMBTRAN starts, so if a report was requested from CICS after the last TRANBKP, COMBTRAN loads the report's copy of TRANSACT, not TRANBKP's.

Fact: no job in `app/jcl` or `app/proc` writes the four seed PS files; the reload jobs only read them (C46). Inference (High): a TCATBALF run replaces the category balances that POSTTRAN accumulated with the seed values.

### 2.2 Scheduled chains

The two scheduler files cover different jobs; no file orders the whole batch cycle (01 Open Question 5). Both are shown as written.

```mermaid
flowchart LR
    subgraph CTRLM_DAILY["Control-M daily"]
        d1[CLOSEFIL] --> d2[TRANBKP] --> d3[WAITSTEP] --> d4[OPENFIL]
    end
    subgraph CTRLM_MONTHLY["Control-M monthly"]
        m1[CLOSEFIL] --> m2[INTCALC] --> m3[COMBTRAN] --> m4[WAITSTEP] --> m5[OPENFIL]
    end
    subgraph CTRLM_WEEKLY["Control-M weekly"]
        w0[MNTTRDB2<br/>optional DB2] --> w1[CLOSEFIL] --> w2[DISCGRP] --> w3[WAITSTEP] --> w4[OPENFIL]
        w0 --> w5[TRANEXTR<br/>optional DB2]
    end
    subgraph CA7["CA-7 triggers"]
        c1[CLOSEFIL] --> c2[CBPAUP0J<br/>optional IMS] --> c3[POSTTRAN] --> c4[WAITSTEP] --> c5[OPENFIL]
        c6[CLOSEFIL] --> c7[TRANTYPE] --> c8[WAITSTEP]
        c8 --> c9a[CLOSEFIL1<br/>no JCL member] --> c10[TRANCATG]
        c8 --> c9b[CLOSEFIL2<br/>no JCL member] --> c11[TCATBALF]
        c12[CLOSEFIL] --> c13[READACCT] --> c14[READCARD] --> c15[READCUST] --> c16[READXREF] --> c17[WAITSTEP] --> c18[OPENFIL]
        c19[CLOSEFIL] --> c20[CREASTMT] --> c21[TXT2PDF1] --> c22[WAITSTEP] --> c23[OPENFIL]
        c24[CLOSEFIL] --> c25[PRTCATBL] --> c26[WAITSTEP] --> c27[OPENFIL]
    end
```

Sources: Control-M daily [CardDemo.controlm:4-22](../app/scheduler/CardDemo.controlm#L4-L22), weekly [CardDemo.controlm:27-62](../app/scheduler/CardDemo.controlm#L27-L62), monthly [CardDemo.controlm:65-89](../app/scheduler/CardDemo.controlm#L65-L89). CA-7 `TRIGGERED JOBS` entries [CardDemo.ca7:43](../app/scheduler/CardDemo.ca7#L43), [70](../app/scheduler/CardDemo.ca7#L70), [97](../app/scheduler/CardDemo.ca7#L97), [124](../app/scheduler/CardDemo.ca7#L124), [162](../app/scheduler/CardDemo.ca7#L162), [189](../app/scheduler/CardDemo.ca7#L189), [216-217](../app/scheduler/CardDemo.ca7#L216-L217), [244](../app/scheduler/CardDemo.ca7#L244), [271](../app/scheduler/CardDemo.ca7#L271), [340](../app/scheduler/CardDemo.ca7#L340), [367](../app/scheduler/CardDemo.ca7#L367), [394](../app/scheduler/CardDemo.ca7#L394), [421](../app/scheduler/CardDemo.ca7#L421), [448](../app/scheduler/CardDemo.ca7#L448), [453](../app/scheduler/CardDemo.ca7#L453), [468](../app/scheduler/CardDemo.ca7#L468), [495](../app/scheduler/CardDemo.ca7#L495), [522](../app/scheduler/CardDemo.ca7#L522), [527](../app/scheduler/CardDemo.ca7#L527), [537](../app/scheduler/CardDemo.ca7#L537), [564](../app/scheduler/CardDemo.ca7#L564), [569](../app/scheduler/CardDemo.ca7#L569).

Simplification: in CA-7, the same job name (`WAITSTEP`, `CLOSEFIL`, `OPENFIL`) is defined more than once with different triggers. The `TRANCATG`/`TCATBALF` branches each trigger `WAITSTEP` → `CLOSEFIL` again ([CardDemo.ca7:298-335](../app/scheduler/CardDemo.ca7#L298-L335)). The diagram splits the listing into separate chains at each `CLOSEFIL` entry. Inference (Med): the CA-7 listing is several job streams concatenated, not one chain.

TRANREPT has no scheduler entry. It is submitted from CICS by CORPT00C ([README.md:322](../README.md#L322)).

## 3. Program-to-file matrix

R = read, B = browse, W = write, U = update/rewrite, D = delete. Online access is through the CICS FILE name in brackets.

| Program | ACCTDATA | CARDDATA | CARDXREF | CUSTDATA | TRANSACT | TCATBALF | DISCGRP | TRANTYPE | TRANCATG | USRSEC | Other |
|---|---|---|---|---|---|---|---|---|---|---|---|
| COSGN00C | | | | | | | | | | R | |
| COACTVWC | R [ACCTDAT] | | R [CXACAIX] | R [CUSTDAT] | | | | | | | |
| COACTUPC | U [ACCTDAT] | | R [CXACAIX] | U [CUSTDAT] | | | | | | | |
| COCRDLIC | | B [CARDDAT] | | | | | | | | | |
| COCRDSLC | | R [CARDDAT] | | | | | | | | | |
| COCRDUPC | | U [CARDDAT] | | | | | | | | | |
| COTRN00C | | | | | B | | | | | | |
| COTRN01C | | | | | R | | | | | | |
| COTRN02C | | | R [CCXREF, CXACAIX] | | B, W | | | | | | |
| COBIL00C | U [ACCTDAT] | | R [CXACAIX] | | B, W | | | | | | |
| CORPT00C | | | | | | | | | | | TD queue JOBS: W |
| COUSR00C / 01C / 02C / 03C | | | | | | | | | | B / W / U / D | |
| CBACT01C | R | | | | | | | | | | 3 PS outputs: W |
| CBACT02C | | R | | | | | | | | | |
| CBACT03C | | | R | | | | | | | | |
| CBCUS01C | | | | R | | | | | | | |
| CBACT04C | U | | R (AIX path) | | | R | R | | | | SYSTRAN(+1): W |
| CBTRN01C (Inference Med, no JCL) | R | R | R | R | R | | | | | | DALYTRAN: R |
| CBTRN02C | U | | R | | W | R/W/U | | | | | DALYTRAN: R; DALYREJS(+1): W |
| CBTRN03C | | | R | | R (TRANSACT.DALY GDG copy) | | | R | R | | DATEPARM: R; TRANREPT(+1): W |
| CBSTM03A + CBSTM03B | R | | R | R | R (TRXFL sorted copy) | | | | | | STATEMNT.PS/.HTML: W |
| CBEXPORT | R | R | R | R | R | | | | | | EXPORT.DATA: W |
| CBIMPORT | | | | | | | | | | | EXPORT.DATA: R; *.IMPORT: W |

Row sources: §2.1 and §2.2 of [01-inventory.md](01-inventory.md). Dataset for each batch DD: §4.1 of the same file.

```mermaid
flowchart LR
    subgraph Online
        COSGN00C; COUSRxx["COUSR00C-03C"]; COACTVWC; COACTUPC; COCRDLIC; COCRDSLC; COCRDUPC; COTRN00C; COTRN01C; COTRN02C; COBIL00C
    end
    subgraph Batch
        CBACT04C; CBTRN02C; CBTRN03C; CBSTM03["CBSTM03A/B"]; CBEXPORT; CBREAD["CBACT01C/02C/03C, CBCUS01C"]
    end
    ACCT[(ACCTDATA)]; CARD[(CARDDATA)]; XREF[(CARDXREF)]; CUST[(CUSTDATA)]; TRAN[(TRANSACT)]; TCAT[(TCATBALF)]; DISC[(DISCGRP)]; TTYP[(TRANTYPE)]; TCAG[(TRANCATG)]; USR[(USRSEC)]

    COSGN00C -->|R| USR
    COUSRxx -->|B/W/U/D| USR
    COACTVWC -->|R| ACCT & XREF & CUST
    COACTUPC -->|U| ACCT & CUST
    COACTUPC -->|R| XREF
    COCRDLIC -->|B| CARD
    COCRDSLC -->|R| CARD
    COCRDUPC -->|U| CARD
    COTRN00C -->|B| TRAN
    COTRN01C -->|R| TRAN
    COTRN02C -->|R| XREF
    COTRN02C -->|W| TRAN
    COBIL00C -->|U| ACCT
    COBIL00C -->|R| XREF
    COBIL00C -->|W| TRAN

    CBACT04C -->|U| ACCT
    CBACT04C -->|R| XREF & TCAT & DISC
    CBTRN02C -->|U| ACCT & TCAT
    CBTRN02C -->|R| XREF
    CBTRN02C -->|W| TRAN
    CBTRN03C -->|R| XREF & TTYP & TCAG & TRAN
    CBSTM03 -->|R| ACCT & XREF & CUST & TRAN
    CBEXPORT -->|R| ACCT & CARD & XREF & CUST & TRAN
    CBREAD -->|R| ACCT & CARD & XREF & CUST
```

The graph leaves out CBTRN01C (no JCL; inferred mapping only) and the non-VSAM outputs. The table above is the complete program-level version; COMEN01C, COADM01C, COBSWAIT and CSUTLDTC have no file access (C47). JCL utility steps (IDCAMS, SORT) are in §2.1 and the tables below.

Most-shared file: CARDXREF is read by 11 rows of the matrix: 4 online, 7 batch (C34).

Files written by both online programs and scheduled batch, and therefore needing coordination during batch:

| File | Online writers | Batch writers (programs; JCL utility steps) |
|---|---|---|
| ACCTDATA | COACTUPC, COBIL00C | CBTRN02C, CBACT04C |
| TRANSACT | COTRN02C, COBIL00C | CBTRN02C; COMBTRAN (REPRO); TRANBKP (delete/define) |

Count: C35 (program writers in the matrix).

CLOSEFIL closes the CICS files `TRANSACT`, `CCXREF`, `ACCTDAT`, `CXACAIX` and `USRSEC`; OPENFIL reopens the same five ([CLOSEFIL.jcl:26-30](../app/jcl/CLOSEFIL.jcl#L26-L30), [OPENFIL.jcl:26-30](../app/jcl/OPENFIL.jcl#L26-L30)). `CARDDAT`, `CARDAIX` and `CUSTDAT` are not closed.

Load jobs with no scheduler entry (C44) also delete and reload online files:

| Job | File rebuilt | Closes the CICS file itself (C45) | Source |
|---|---|---|---|
| ACCTFILE | ACCTDATA | No | [ACCTFILE.jcl:25-61](../app/jcl/ACCTFILE.jcl#L25-L61) |
| CARDFILE | CARDDATA + AIX | Yes: `CARDDAT`, `CARDAIX` | [CARDFILE.jcl:26-27](../app/jcl/CARDFILE.jcl#L26-L27), [CARDFILE.jcl:36-75](../app/jcl/CARDFILE.jcl#L36-L75), [CARDFILE.jcl:122-123](../app/jcl/CARDFILE.jcl#L122-L123) |
| CUSTFILE | CUSTDATA | Yes: `CUSTDAT` | [CUSTFILE.jcl:26](../app/jcl/CUSTFILE.jcl#L26), [CUSTFILE.jcl:35-71](../app/jcl/CUSTFILE.jcl#L35-L71), [CUSTFILE.jcl:80](../app/jcl/CUSTFILE.jcl#L80) |
| TRANFILE | TRANSACT + AIX | Yes: `TRANSACT`, `CXACAIX` | [TRANFILE.jcl:26-27](../app/jcl/TRANFILE.jcl#L26-L27), [TRANFILE.jcl:35-74](../app/jcl/TRANFILE.jcl#L35-L74), [TRANFILE.jcl:120-121](../app/jcl/TRANFILE.jcl#L120-L121) |
| XREFFILE | CARDXREF + AIX | No | [XREFFILE.jcl:25-64](../app/jcl/XREFFILE.jcl#L25-L64) |
| DUSRSECJ | USRSEC | No | [DUSRSECJ.jcl:62-87](../app/jcl/DUSRSECJ.jcl#L62-L87) |

## 4. Static CALLs

Online transfers are `XCTL` (§1). These are the static `CALL`s in `app/cbl` and `app/cpy` (C48):

| Caller | Called | What it is | Source |
|---|---|---|---|
| CORPT00C, COTRN02C, COACTUPC (through copybook `CSUTLDPY`) | CSUTLDTC | COBOL subprogram in `app/cbl`; CORPT00C checks the result's severity code | [CORPT00C.cbl:392-396](../app/cbl/CORPT00C.cbl#L392-L396), [CORPT00C.cbl:412](../app/cbl/CORPT00C.cbl#L412), [COTRN02C.cbl:393](../app/cbl/COTRN02C.cbl#L393), [COTRN02C.cbl:413](../app/cbl/COTRN02C.cbl#L413), [CSUTLDPY.cpy:293](../app/cpy/CSUTLDPY.cpy#L293) copied at [COACTUPC.cbl:4232](../app/cbl/COACTUPC.cbl#L4232) (C50) |
| CSUTLDTC | CEEDAYS | Language Environment callable service | [CSUTLDTC.cbl:116](../app/cbl/CSUTLDTC.cbl#L116) |
| CBACT01C | COBDATFT | assembler, [app/asm/COBDATFT.asm](../app/asm/COBDATFT.asm) | [CBACT01C.cbl:231](../app/cbl/CBACT01C.cbl#L231) |
| CBSTM03A | CBSTM03B | COBOL subroutine, 13 call sites | [CBSTM03A.CBL:351](../app/cbl/CBSTM03A.CBL#L351) (first) |
| COBSWAIT | MVSWAIT | assembler, [app/asm/MVSWAIT.asm](../app/asm/MVSWAIT.asm) | [COBSWAIT.cbl:38](../app/cbl/COBSWAIT.cbl#L38) |
| 11 batch programs | CEE3ABD | Language Environment abend service | C48 |

COBSWAIT is the program that WAITSTEP runs ([WAITSTEP.jcl:22](../app/jcl/WAITSTEP.jcl#L22)), the wait job in every §2.2 chain. It is a batch program despite its `CO` prefix.

## Appendix – Count commands

Run from the repo root. Inside table cells, `\|` stands for a plain `|`.

| ID | Command | Result |
|---|---|---|
| C34 | `awk -F'\|' '/^[\|] (CO\|CB)/ && NF==14 && $5 ~ /R/' assessment/02-dependency-map.md \| wc -l` (`NF==14` keeps only the 12-column matrix rows; column 5 = CARDXREF; CBSTM03A + CBSTM03B share one row) | 11 |
| C35 | `awk -F'\|' '/^[\|] (CO\|CB)/ && NF==14 {for(i=3;i<=12;i++) if($i ~ /(^\|[^A-Za-z])[WUD]([^A-Za-z]\|$)/) print $2"\|"i}' assessment/02-dependency-map.md \| awk -F'\|' '{w[$2]=w[$2] $1} END{for(k in w) if (w[k] ~ / CO/ && w[k] ~ / CB/) {print "column", k; n++}; print n, "files"}'` lists the columns that have both CO* and CB* writers | 2 files: columns 3 (ACCTDATA) and 7 (TRANSACT) |
| C44 | `grep -cE 'ACCTFILE\|CARDFILE\|CUSTFILE\|TRANFILE\|XREFFILE\|DUSRSECJ' app/scheduler/*` | 0 in each scheduler file |
| C45 | `for j in ACCTFILE CARDFILE CUSTFILE TRANFILE XREFFILE DUSRSECJ; do echo $j $(grep -c 'CEMT SET FIL(.*) CLO' app/jcl/$j.jcl); done` | ACCTFILE 0, CARDFILE 2, CUSTFILE 1, TRANFILE 2, XREFFILE 0, DUSRSECJ 0 |
| C46 | `grep -rnE -B1 '(TCATBALF\|DISCGRP\|TRANTYPE\|TRANCATG)\.PS *$' app/jcl app/proc \| awk '/\.PS *$/{r++} /DISP=SHR/{s++} END{print r, "references;", s, "with DISP=SHR"}'` (the DD line or the line before it) | 7 references; 7 with `DISP=SHR` |
| C47 | `grep -cE 'SELECT \|DATASET\|FILE *\(' app/cbl/COMEN01C.cbl app/cbl/COADM01C.cbl app/cbl/COBSWAIT.cbl app/cbl/CSUTLDTC.cbl` | 0 each |
| C48 | `grep -HE "^.{6}[^*].*\bCALL +['\"]" app/cbl/* app/cpy/* \| sed -E "s#^app/c[a-z]+/([A-Z0-9]+)\.[a-zA-Z]+:.*CALL +['\"]([A-Z0-9]+).*#\1 \2#" \| sort \| uniq -c \| awk '{print} $3=="CEE3ABD"{n++} END{print n, "CEE3ABD callers"}'` (non-comment lines; call sites per caller–called pair) | CBSTM03A → CBSTM03B 13; CORPT00C → CSUTLDTC 2; COTRN02C → CSUTLDTC 2; 1 each for CSUTLDPY → CSUTLDTC, CEEDAYS, COBDATFT, MVSWAIT; 11 CEE3ABD callers |
| C50 | `grep -c 'COPY CSUTLDPY' app/cbl/* \| grep -v ':0$'` | `app/cbl/COACTUPC.cbl:1` |
