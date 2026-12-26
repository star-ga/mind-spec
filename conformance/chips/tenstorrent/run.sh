#!/bin/bash
# The two integer tests on one Tensix core of a Tenstorrent chip, in the simulator of the vendor (ttsim).
# usage: bash run.sh LIBTTSIM.so [LIBTTSIM.so ...]     for example libttsim_wh.so (Wormhole) and libttsim_bh.so (Blackhole)
# Measured with tt-metalium 0.84.0 (packages tt-metalium, tt-metalium-dev and tt-metalium-jit for Ubuntu 24.04) and ttsim v1.20.0.
# Needs also: g++ 13, nlohmann-json3-dev, python3. The MPI library of Ubuntu 24.04 has no MPIX_Comm_revoke, which one device does not call,
# so the link allows that name to be open.
# Status: 0 all equal in two runs and each control red; 1 a difference; 2 a control that is not red; 3 a step failed.
set -u; [ $# -ge 1 ] || { sed -n 2,4p "$0"; exit 64; }
sims=(); for s in "$@"; do sims+=("$(realpath "$s")"); done
cd "$(dirname "$0")" || exit 3; D=$PWD; W=$(mktemp -d) || exit 3; trap 'rm -rf "$W"' EXIT; bad=0; loose=0
export TT_METAL_SLOW_DISPATCH_MODE=1 TT_METAL_DISABLE_SFPLOADMACRO=1
for t in dot matvec; do g++ -std=c++20 -O1 -DFMT_HEADER_ONLY -DSPDLOG_FMT_EXTERNAL $t/host.cpp -o "$W/$t" -ltt_metal -ltt_stl -Wl,--allow-shlib-undefined > "$W/gcc.log" 2>&1 || { grep -m5 error "$W/gcc.log"; exit 3; }; done
one() { mkdir -p "$W/run" && cd "$W/run" && rm -f result.txt && timeout 600 "$W/$1" "$D/$1" $2 > run.log 2>&1 && [ -s result.txt ] || { grep -m4 -E 'error|critical' run.log; exit 3; }; }
for s in "${sims[@]}"; do n=$(basename "$s" .so); export TT_METAL_SIMULATOR=$s TT_METAL_CACHE=$W/cache_$n
  for t in dot matvec; do
    for r in 1 2; do one $t ""; python3 -I "$D/../reference.py" check "$n simulated, run $r" $t result.txt || bad=1; done
    one $t control; python3 -I "$D/../reference.py" check "$n simulated, control" $t result.txt && loose=1
  done; done
[ $loose = 0 ] || { echo "VERDICT: INVALID, a control is not red"; exit 2; }
[ $bad = 0 ] && echo "VERDICT: EQUAL, each control red" || { echo "VERDICT: DIFFERENT"; exit 1; }
