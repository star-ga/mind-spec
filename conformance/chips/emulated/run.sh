#!/bin/bash
# The two MIND programs on emulated processors: s390x (big-endian), RISC-V 64 and POWER (little-endian).
# usage: MINDC=/path/of/mindc bash run.sh
# Needs on Ubuntu 24.04: LLVM and MLIR 20 (mlir-opt, mlir-translate, clang, lld), qemu-user-static, python3, and the C libraries
#   libc6-dev-s390x-cross libc6-dev-riscv64-cross libc6-dev-ppc64el-cross libgcc-13-dev-s390x-cross libgcc-13-dev-riscv64-cross libgcc-13-dev-ppc64el-cross
# mindc writes the program as MLIR text, LLVM makes the machine code of each processor, and QEMU runs it. print.c holds the two print functions.
# Status: 0 all equal and each control red; 1 a difference; 2 a control that is not red; 3 a step failed.
set -u; cd "$(dirname "$0")" || exit 3; D=$PWD/..; B=${LLVM:-/usr/lib/llvm-20/bin}; export PATH="$B:$PATH"; MINDC=${MINDC:-mindc}
W=$(mktemp -d) || exit 3; trap 'rm -rf "$W"' EXIT
P="--convert-scf-to-cf --convert-cf-to-llvm --convert-arith-to-llvm --convert-func-to-llvm --reconcile-unrealized-casts"
"$MINDC" --version | head -1; clang --version | head -1; qemu-s390x-static --version | head -1; bad=0; loose=0
for t in dot matvec; do
  cp "$D/$t.mind" "$W/$t.mind"
  # the control: add in place of multiply
  sed 's/let low = x \* (y & 65535);/let low = x + (y \& 65535);/; s/weight(r, c) \* value(c)/weight(r, c) + value(c)/' "$D/$t.mind" > "$W/${t}_control.mind"
  cmp -s "$W/$t.mind" "$W/${t}_control.mind" && { echo "the control of $t is the program itself"; exit 3; }
  for v in $t ${t}_control; do
    "$MINDC" "$W/$v.mind" --emit-mlir > "$W/$v.mlir" && mlir-opt "$W/$v.mlir" $P -o "$W/$v.l.mlir" && mlir-translate --mlir-to-llvmir "$W/$v.l.mlir" -o "$W/$v.ll" || { echo "$v: no LLVM text"; exit 3; }
  done
done
for m in s390x:s390x:-march=z13 riscv64:riscv64:-march=rv64gc:-mabi=lp64d powerpc64le:ppc64le:-mcpu=pwr8; do
  IFS=: read -r a q f g <<< "$m"; T=$a-linux-gnu; G=$(ls -d /usr/lib/gcc-cross/$T/* | tail -1)
  for t in dot matvec; do for v in $t ${t}_control; do
    clang --target=$T $f $g -O2 -static -fuse-ld=lld -B"$G" -L"$G" -L/usr/$T/lib -isystem /usr/$T/include -Wno-override-module print.c "$W/$v.ll" -o "$W/$v.$a" || { echo "$v $a: no program"; exit 3; }
  done
  for n in 1 2; do qemu-$q-static "$W/$t.$a" > "$W/r" || exit 3; python3 -I "$D/reference.py" check "$a emulated, run $n" $t "$W/r" || bad=1; done
  qemu-$q-static "$W/${t}_control.$a" > "$W/r" || exit 3; python3 -I "$D/reference.py" check "$a emulated, control" $t "$W/r" && loose=1
  done
done
[ $loose = 0 ] || { echo "VERDICT: INVALID, a control is not red"; exit 2; }
[ $bad = 0 ] && echo "VERDICT: EQUAL, each control red" || { echo "VERDICT: DIFFERENT"; exit 1; }
