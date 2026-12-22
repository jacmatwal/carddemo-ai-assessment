#!/usr/bin/env bash
# Run the original COBOL on the cases, to get expected results for the rebuild.
# Needs GnuCOBOL (see ../oracle/README.md). Output: ../oracle/out/cases/<name>/
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
OR=$HERE/../oracle
APP=$HERE/../../app
run() {  # name, folder with the input files
  ORACLE_DATA=$2 "$OR/run_cbtrn02c.sh" "$2/dailytran.txt" "cases/$1" > /dev/null
  echo "$1: return code $(cat "$OR/out/cases/$1/rc.txt")"
}
python3 -I "$HERE/make_cases.py"
run rules     "$HERE/cases/rules"
run duplicate "$HERE/cases/duplicate"

# F4: correct the duplicate ID and run again, on the files the stopped run left behind.
RERUN=$OR/work/rerun-input
rm -rf "$RERUN"; mkdir -p "$RERUN"
cp "$HERE"/cases/corrected/{dailytran,cardxref}.txt "$RERUN"
cp "$OR"/out/cases/duplicate/{acctdata,tcatbal}.txt "$RERUN"
run rerun     "$RERUN"
run corrected "$HERE/cases/corrected"

# F1: the same one-line fix in a throwaway copy of the COBOL (kept in work/, not committed).
FIXED=$OR/work/CBTRN02C-f1-fix.cbl
sed 's/- ACCT-CURR-CYC-DEBIT/+ ACCT-CURR-CYC-DEBIT/' "$APP/cbl/CBTRN02C.cbl" > "$FIXED"
diff "$APP/cbl/CBTRN02C.cbl" "$FIXED" > "$OR/out/cases/f1-fix.diff" || true
export ORACLE_SRC=$FIXED BUILD_NAME=f1-fix
run f1-fix-rules  "$HERE/cases/rules"
run f1-fix-sample "$APP/data/ASCII"
