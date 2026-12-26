#!/bin/bash
# The two integer tests as hardware modules, simulated with Verilator. usage: bash run.sh     Needs: verilator, g++, make, python3
# Status: 0 both equal in two runs and each control red; 1 a difference; 2 a control that is not red; 3 a step failed.
set -u; cd "$(dirname "$0")" || exit 3; D=$PWD; W=$(mktemp -d) || exit 3; trap 'rm -rf "$W"' EXIT; verilator --version; bad=0; loose=0
for t in dot:bench:'a \* b':'a + b' matvec:bench_matvec:'wide \* value':'wide + value'; do IFS=: read -r n b from to <<< "$t"
  for v in test control; do mkdir -p "$W/$n.$v"; if [ $v = test ]; then cp $n.v "$W/$n.$v/$n.v"; else sed "s/$from/$to/" $n.v > "$W/$n.$v/$n.v"; cmp -s $n.v "$W/$n.$v/$n.v" && exit 3; fi
    (cd "$W/$n.$v" && verilator --cc --exe --build -Wall -Wno-UNUSEDSIGNAL --top-module $n $n.v "$D/$b.cpp" > build.log 2>&1) || { tail -5 "$W/$n.$v/build.log"; exit 3; }; done
  for r in 1 2; do "$W/$n.test/obj_dir/V$n" > "$W/r" || exit 3; python3 -I ../reference.py check "verilog simulated, run $r" $n "$W/r" || bad=1; done
  "$W/$n.control/obj_dir/V$n" > "$W/r" || exit 3; python3 -I ../reference.py check "verilog simulated, control" $n "$W/r" && loose=1
done
[ $loose = 0 ] || { echo "VERDICT: INVALID, a control is not red"; exit 2; }
[ $bad = 0 ] && echo "VERDICT: EQUAL, each control red" || { echo "VERDICT: DIFFERENT"; exit 1; }
