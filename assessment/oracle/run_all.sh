#!/usr/bin/env bash
# Every oracle run used in 03b-oracle-comparison.md, in order. Run from anywhere.
# Derived daily-transaction files are cut from app/data/ASCII/dailytran.txt
# (the sample itself is never changed) and kept in work/inputs/.
set -euo pipefail
OR=$(cd "$(dirname "$0")" && pwd)
D=$OR/../../app/data/ASCII/dailytran.txt
IN=$OR/work/inputs
mkdir -p "$IN"
head -154 "$D" > "$IN/upto154.txt"     # F1: state of account 7 just before line 155
sed '154d' "$D"  > "$IN/no154.txt"     # F1: the same run without the line-154 credit
head -2 "$D"     > "$IN/prefix2.txt"   # P2-P5 worked examples after two records

"$OR/run_cbtrn02c.sh" "$IN/upto154.txt" f1_upto154
"$OR/run_cbtrn02c.sh" "$IN/no154.txt"   f1_no154
"$OR/run_cbtrn02c.sh" "$IN/prefix2.txt" prefix2
BUILD_NAME=osvs-off COBFLAGS="-std=ibm -fsign=EBCDIC -fno-arithmetic-osvs" "$OR/run_cbtrn02c.sh" "$D" osvs_off
"$OR/run_cbtrn02c.sh"                                  # full sample, default options: out/cbtrn02c
"$OR/run_cbact04c.sh"                                  # reads out/cbtrn02c
"$OR/run_compiler_check.sh"                            # 03b section 6: dialects and synthetic records
"$OR/../rebuild/run_original.sh"                       # the rebuild's cases, and the F1 fix
