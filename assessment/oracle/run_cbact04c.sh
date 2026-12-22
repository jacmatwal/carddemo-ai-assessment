#!/usr/bin/env bash
# Oracle run of CBACT04C (job INTCALC, step STEP15) for finding F9.
# Compiles app/cbl/CBACT04C.cbl unmodified with GnuCOBOL and runs it once on
# the ACCOUNT and TCATBAL files that the CBTRN02C oracle run produced (the
# order POSTTRAN -> INTCALC), plus the sample CARDXREF and DISCGRP files.
# Needs out/cbtrn02c/ from run_cbtrn02c.sh. Writes text to out/cbact04c/.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
OR=$ROOT/assessment/oracle
BUILD=$OR/build
WORK=$OR/work/cbact04c
OUT=$OR/out/cbact04c
PREV=$OR/out/cbtrn02c
DATA=$ROOT/app/data/ASCII
FLAGS="-std=ibm -fsign=EBCDIC"     # see README: compile options
PARM=2022071800                    # INTCALC.jcl:22

rm -rf "$WORK" "$OUT"
mkdir -p "$BUILD" "$WORK" "$OUT"

# 1. Compile. CBACT04C has PROCEDURE DIVISION USING, so it is built as a
#    callable module and started by the PARMDRV shim.
cobc -m $FLAGS -I "$ROOT/app/cpy" -o "$BUILD/CBACT04C.so" "$ROOT/app/cbl/CBACT04C.cbl"
cobc -x $FLAGS -o "$BUILD/PARMDRV" "$OR/shims/PARMDRV.cbl"
cobc -m $FLAGS -o "$BUILD/CEE3ABD.so" "$OR/shims/CEE3ABD.cbl"
cobc -x $FLAGS -o "$BUILD/LOADIDX" "$OR/tools/LOADIDX.cbl"
cobc -x $FLAGS -o "$BUILD/DUMPIDX" "$OR/tools/DUMPIDX.cbl"

# 2. Inputs. XREF is loaded with its account-number alternate key, as
#    CBACT04C's SELECT declares it (CBACT04C.cbl:34-39).
load() { DD_INFILE=$2 DD_OUTFILE=$3 "$BUILD/LOADIDX" "$1"; }
load XREFAIX "$DATA/cardxref.txt"  "$WORK/xref.idx"
load DISCGRP "$DATA/discgrp.txt"   "$WORK/discgrp.idx"
load ACCT    "$PREV/acctdata.txt"  "$WORK/acct.idx"
load TCATBAL "$PREV/tcatbal.txt"   "$WORK/tcatbal.idx"

# 3. Run. DD names from INTCALC.jcl:27-41 map to work files via DD_<name>.
set +e
( cd "$WORK"
  COB_LIBRARY_PATH=$BUILD \
  DD_TCATBALF=$WORK/tcatbal.idx DD_XREFFILE=$WORK/xref.idx \
  DD_DISCGRP=$WORK/discgrp.idx  DD_ACCTFILE=$WORK/acct.idx \
  DD_TRANSACT=$WORK/systran.dat \
  "$BUILD/PARMDRV" CBACT04C "$PARM" > "$OUT/sysout.txt" 2> "$OUT/stderr.txt" )
echo $? > "$OUT/rc.txt"
set -e

# 4. Capture.
COB_LS_FIXED=TRUE DD_INFILE=$WORK/acct.idx DD_OUTFILE=$OUT/acctdata.txt "$BUILD/DUMPIDX" ACCT > /dev/null
fold -w 350 "$WORK/systran.dat" > "$OUT/systran.txt"      # 350-byte TRAN-RECORDs
{ cobc --version | head -1; cobc --info | grep -E "indexed file handler"; dpkg-query -W gnucobol3 2>/dev/null; grep PRETTY_NAME /etc/os-release; } > "$OUT/compiler.txt"

echo "RC=$(cat "$OUT/rc.txt")"; tail -2 "$OUT/sysout.txt"
wc -l "$OUT"/*.txt
