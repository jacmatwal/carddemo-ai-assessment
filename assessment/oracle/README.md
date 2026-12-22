# Oracle: CardDemo batch programs compiled and run under GnuCOBOL

Purpose: independent expected results for the parity tests. The program source in `app/cbl` and `app/cpy` is compiled as it is; nothing in `app/` is edited. One run uses a changed copy: the F1 fix, one line, made in `work/` by [run_original.sh](../rebuild/run_original.sh). Results and their comparison with the agent's trace: [03b-oracle-comparison.md](../03b-oracle-comparison.md).

## How to run

From the repo root, on Ubuntu 24.04 with `apt-get install gnucobol3` (GnuCOBOL 3.1.2, Berkeley DB indexed files):

| Command | What it does | Output |
|---|---|---|
| `assessment/oracle/run_all.sh` | every run below, in order, including the derived daily files for the F1 and prefix runs and the `osvs_off` run | all of `out/` |
| `assessment/oracle/run_cbtrn02c.sh` | compile CBTRN02C, load the sample files, run once (job POSTTRAN). `COBFLAGS` overrides the compile options. | `out/cbtrn02c/` |
| `python3 -I assessment/oracle/compare_cbtrn02c.py` | compare that run with the trace `assessment/scripts/trace_sample.py` | MATCH / MISMATCH per check; exit 1 on any mismatch |
| `assessment/oracle/run_cbtrn02c.sh <daily file> <name>` | same run with another daily-transaction file (used for the F1 counterfactuals and the 2-record prefix) | `out/<name>/` |
| `assessment/oracle/run_cbact04c.sh` | compile CBACT04C, run it on the ACCOUNT and TCATBAL files from `out/cbtrn02c/` (job INTCALC) | `out/cbact04c/` |
| `python3 -I assessment/oracle/check_f9.py` | check finding F9 against that run | CONFIRMED / REFUTED |
| `assessment/oracle/run_compiler_check.sh` | build CBTRN02C under four compiler settings, run each on the sample and on the synthetic records, compare outputs byte for byte with the `-std=ibm` build | `out/compiler/`, `summary.txt` |
| `python3 -I assessment/oracle/synthetic/check_synthetic.py` | outcome of each synthetic case under each setting | table |
| `assessment/rebuild/run_original.sh` | run the original on the rebuild's test cases, and a copy with the F1 fix ([rebuild](../rebuild/README.md)) | `out/cases/` |
| `python3 -I assessment/oracle/bounds.py` | upper bound of every computed value on the sample data vs field capacity | table |

`run_cbtrn02c.sh` also reads three optional variables: `ORACLE_SRC` (compile another source file; used only for the F1 fix), `ORACLE_DATA` (input folder instead of `app/data/ASCII`; used for [synthetic/](synthetic/) and the rebuild's cases) and `BUILD_NAME` (keeps builds with different options apart).

`build/` and `work/` hold compiled programs and Berkeley DB files; they are rebuilt on every run and not committed. `out/` holds every captured output as text and is committed.

## Shims

These stand between the unmodified programs and the platform.

| Shim | File | Used by | Why it is needed |
|---|---|---|---|
| `CEE3ABD` stub | [shims/CEE3ABD.cbl](shims/CEE3ABD.cbl) | CBTRN02C, CBACT04C (abend paths only) | Both programs `CALL 'CEE3ABD'` to abend. That is a z/OS Language Environment service; GnuCOBOL has none. The stub prints the abend code and stops with RETURN-CODE = code (OS exit status = code mod 256, so 999 shows as 231). Reached only in the rebuild's duplicate-ID case (`out/cases/duplicate/`). |
| Program search path | `COB_LIBRARY_PATH=build/...` in the run scripts | both | Stands in for the JCL `STEPLIB`. GnuCOBOL finds the dynamically called `CEE3ABD` (and, for CBACT04C, the program itself) through it. |
| File assignment by environment variable | `DD_<name>=<path>` in the run scripts | both | Stands in for the JCL `DD` statements. With `-std=ibm`, `ASSIGN TO XREFFILE` is an external name, and GnuCOBOL looks up `DD_XREFFILE` at open time. DD names come from POSTTRAN.jcl and INTCALC.jcl. |
| Loader | [tools/LOADIDX.cbl](tools/LOADIDX.cbl) and step 2 of each run script | both | Builds the indexed files from `app/data/ASCII` with the record length and key(s) of the program's own `SELECT`/`FD`. Record content is copied unchanged; a line shorter than the record is padded with spaces (`cardxref.txt` lines are 36 bytes, the record is 50). Two text fixes happen before loading: `tcatbal.txt` has CRLF line ends on 49 of 50 lines (CRs removed), and DALYTRAN is a fixed 350-byte sequential file (newlines removed). TRANSACT is not loaded: each run starts without it, and CBTRN02C creates it with `OPEN OUTPUT`. |
| PARM driver | [shims/PARMDRV.cbl](shims/PARMDRV.cbl) | CBACT04C only | Not on the original list of allowed shims; added because CBACT04C cannot run without it. CBACT04C reads the JCL `PARM='2022071800'` through `PROCEDURE DIVISION USING`. GnuCOBOL cannot pass a PARM to a main program, so the driver builds the same halfword-length + text area and `CALL`s the unmodified program. |

Capture tools (read outputs only, do not touch the programs): [tools/DUMPIDX.cbl](tools/DUMPIDX.cbl) writes an indexed file in key order as text, one record per line at its full length. That needs `COB_LS_FIXED=TRUE`, which the run scripts set; without it GnuCOBOL drops trailing spaces. `fold` splits the fixed-length sequential outputs (DALYREJS 430 bytes, SYSTRAN 350 bytes) into lines; the last line has no newline, so count records with `awk 'END{print NR}'`, not `wc -l`.

Clock: `run_compiler_check.sh` pins `FUNCTION CURRENT-DATE` with `COB_CURRENT_DATE` so runs can be compared; GnuCOBOL still takes the hundredths of a second from the real clock. Other runs use the real clock.

## Compile options

`-std=ibm -fsign=EBCDIC` for every program. `run_compiler_check.sh` also builds CBTRN02C with `-std=mvs`, `-std=default` and `-std=ibm -fdefaultbyte=0` (03b §6.3).

| Option | Effect | Why |
|---|---|---|
| `-std=ibm` | IBM dialect: `ASSIGN` names are external (DD-like), OS/VS-style arithmetic, big-endian binary | closest GnuCOBOL setting to Enterprise COBOL |
| `-fsign=EBCDIC` | signed zoned-decimal fields use `{`/`A`–`I` (+0..+9) and `}`/`J`–`R` (−0..−9) in the last byte | the ASCII sample files use that encoding (03-business-rules.md C4); without it the amounts would decode wrongly |

## Platform differences (not shims, but they limit what the oracle proves)

| Difference | Effect on results |
|---|---|
| GnuCOBOL 3.1.2, not IBM Enterprise COBOL | Same source semantics for the statements these programs use (MOVE, ADD, COMPUTE, READ/WRITE/REWRITE, INITIALIZE). Compiler-option-dependent behaviour is not reproduced. |
| Berkeley DB indexed files, not VSAM KSDS | Same key-sequenced access and file status codes for the paths exercised. CBACT04C's alternate key is stored by Berkeley DB; z/OS uses the AIX path DD `XREFFIL1` (INTCALC.jcl:31) instead. |
| ASCII, not EBCDIC | Byte comparisons and key order are ASCII. Every file read or dumped in key order here (TCATBAL, ACCOUNT, TRANSACT) has all-digit keys, so the order is the same as EBCDIC. DISCGRP has letter keys (`DEFAULT`, `ZEROAPR`) but is only read by key. |
| Initial contents of WORKING-STORAGE without `VALUE` | GnuCOBOL fills it per data type (spaces for alphanumeric), or with X'00' under `-fdefaultbyte=0`, and the TRANSACT FILLER follows (03b §6.3). z/OS: UNKNOWN. |
| Clock | `TRAN-PROC-TS` and the SYSTRAN timestamps are the run's own clock. |
