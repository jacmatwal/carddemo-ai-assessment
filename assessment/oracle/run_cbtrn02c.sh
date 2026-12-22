#!/usr/bin/env bash
# Oracle run of CBTRN02C (job POSTTRAN, step STEP15) on the ASCII sample data.
# Compiles app/cbl/CBTRN02C.cbl unmodified with GnuCOBOL, builds its input
# files from app/data/ASCII, runs it once, and writes every output as text to
# assessment/oracle/out/<name>/. Run from anywhere; needs cobc (GnuCOBOL 3.x).
# Usage: run_cbtrn02c.sh [daily-transaction file] [output name]
#   defaults: app/data/ASCII/dailytran.txt and cbtrn02c. The other inputs come
#   from app/data/ASCII unless ORACLE_DATA names another folder (the
#   synthetic runs and the rebuild's cases do that). A different daily file is used for the F1
#   counterfactual and prefix runs (see 03b-oracle-comparison.md).
#   ORACLE_SRC compiles another source file instead of the unmodified program;
#   only the scripts in ../rebuild do that, for the F1 fix.
#   COBFLAGS overrides the compile options; BUILD_NAME keeps builds apart.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
OR=$ROOT/assessment/oracle
BUILD=$OR/build/${BUILD_NAME:-std-ibm}
DATA=${ORACLE_DATA:-$ROOT/app/data/ASCII}
SRC=${ORACLE_SRC:-$ROOT/app/cbl/CBTRN02C.cbl}
DAILY=$(realpath "${1:-$DATA/dailytran.txt}")
NAME=${2:-cbtrn02c}
WORK=$OR/work/$NAME
OUT=$OR/out/$NAME
FLAGS=${COBFLAGS:-"-std=ibm -fsign=EBCDIC"}     # see README: compile options

rm -rf "$WORK" "$OUT"
mkdir -p "$BUILD" "$WORK" "$OUT"

# 1. Compile: the program as-is, the CEE3ABD shim, the loader and dump tools.
cobc -x $FLAGS -I "$ROOT/app/cpy" -o "$BUILD/CBTRN02C" "$SRC"
cobc -m $FLAGS -o "$BUILD/CEE3ABD.so" "$OR/shims/CEE3ABD.cbl"
cobc -x $FLAGS -o "$BUILD/LOADIDX" "$OR/tools/LOADIDX.cbl"
cobc -x $FLAGS -o "$BUILD/DUMPIDX" "$OR/tools/DUMPIDX.cbl"

# 2. Inputs. DALYTRAN is a fixed 350-byte sequential file: drop the newlines.
#    tcatbal.txt has CRLF line ends on 49 of 50 lines: drop the CRs.
tr -d '\n' < "$DAILY" > "$WORK/dalytran.dat"
tr -d '\r' < "$DATA/tcatbal.txt"   > "$WORK/tcatbal.txt"
load() {  # kind, input text file, output indexed file
  DD_INFILE=$2 DD_OUTFILE=$3 "$BUILD/LOADIDX" "$1"
}
load XREF    "$DATA/cardxref.txt" "$WORK/xref.idx"
load ACCT    "$DATA/acctdata.txt" "$WORK/acct.idx"
load TCATBAL "$WORK/tcatbal.txt"  "$WORK/tcatbal.idx"

# 3. Run. DD names from POSTTRAN.jcl:28-42 map to work files via DD_<name>.
set +e
( cd "$WORK"
  COB_LIBRARY_PATH=$BUILD \
  DD_DALYTRAN=$WORK/dalytran.dat DD_TRANFILE=$WORK/transact.idx \
  DD_XREFFILE=$WORK/xref.idx     DD_DALYREJS=$WORK/dalyrejs.dat \
  DD_ACCTFILE=$WORK/acct.idx     DD_TCATBALF=$WORK/tcatbal.idx \
  "$BUILD/CBTRN02C" > "$OUT/sysout.txt" 2> "$OUT/stderr.txt" )
echo $? > "$OUT/rc.txt"
set -e

# 4. Capture. Indexed files are dumped in key order, one record per line.
dump() {  # kind, indexed file, output text file
  COB_LS_FIXED=TRUE DD_INFILE=$2 DD_OUTFILE=$3 "$BUILD/DUMPIDX" "$1" > /dev/null   # full-length lines
}
dump ACCT    "$WORK/acct.idx"     "$OUT/acctdata.txt"
dump TCATBAL "$WORK/tcatbal.idx"  "$OUT/tcatbal.txt"
dump TRAN    "$WORK/transact.idx" "$OUT/transact.txt"
fold -w 430 "$WORK/dalyrejs.dat" > "$OUT/dalyrejs.txt"   # 430-byte reject records
{ cobc --version | head -1; cobc --info | grep -E "indexed file handler"; dpkg-query -W gnucobol3 2>/dev/null; grep PRETTY_NAME /etc/os-release; } > "$OUT/compiler.txt"

echo "RC=$(cat "$OUT/rc.txt")"; tail -3 "$OUT/sysout.txt"
wc -l "$OUT"/*.txt
