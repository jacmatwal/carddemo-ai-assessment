#!/usr/bin/env bash
# Compiler-difference check (03b-oracle-comparison.md section 6).
# Builds CBTRN02C under several GnuCOBOL settings, runs it on the sample data
# and on the synthetic records (synthetic/gen_synthetic.py), and compares every
# output byte for byte with the -std=ibm build. The clock is pinned with
# COB_CURRENT_DATE so TRAN-PROC-TS is the same in every run, except its
# hundredths of a second (TRANSACT bytes 325-326), which GnuCOBOL does not pin.
# Output: out/compiler/<setting>/{sample,synthetic}/ and out/compiler/summary.txt
set -euo pipefail

OR=$(cd "$(dirname "$0")" && pwd)
export COB_CURRENT_DATE="2026/01/02 03:04:05"
SETTINGS=(
  "std-ibm|-std=ibm -fsign=EBCDIC"                          # the default build
  "std-mvs|-std=mvs -fsign=EBCDIC"
  "std-default|-std=default -fsign=EBCDIC"                  # GnuCOBOL's own dialect
  "ibm-defaultbyte0|-std=ibm -fsign=EBCDIC -fdefaultbyte=0" # WORKING-STORAGE without VALUE = X'00'
)
FILES="rc.txt sysout.txt stderr.txt dalyrejs.txt acctdata.txt tcatbal.txt transact.txt"

python3 -I "$OR/synthetic/gen_synthetic.py"
for s in "${SETTINGS[@]}"; do
  b=${s%%|*}; flags=${s#*|}
  BUILD_NAME=$b COBFLAGS=$flags "$OR/run_cbtrn02c.sh" "" "compiler/$b/sample" > /dev/null
  BUILD_NAME=$b COBFLAGS=$flags ORACLE_DATA=$OR/synthetic \
    "$OR/run_cbtrn02c.sh" "$OR/synthetic/dailytran.txt" "compiler/$b/synthetic" > /dev/null
  echo "$flags" > "$OR/out/compiler/$b/flags.txt"
done

same() {  # file a, file b: 0 if equal (TRANSACT: bytes 325-326 masked)
  if [[ $1 == */transact.txt ]]; then
    cmp -s <(cut -c1-324,327-350 "$1") <(cut -c1-324,327-350 "$2")
  else
    cmp -s "$1" "$2"
  fi
}
{
  echo "setting | data | files identical to std-ibm | differing files"
  for s in "${SETTINGS[@]:1}"; do
    b=${s%%|*}
    for d in sample synthetic; do
      n=0; diffs=""
      for f in $FILES; do
        if same "$OR/out/compiler/std-ibm/$d/$f" "$OR/out/compiler/$b/$d/$f"; then n=$((n+1)); else diffs="$diffs $f"; fi
      done
      echo "$b | $d | $n of 7 |${diffs:- none}"
    done
  done
} | tee "$OR/out/compiler/summary.txt"
