#!/bin/bash
# The two integer tests on the first OpenCL GPU of an Ubuntu 24.04 machine.
# usage: bash run.sh            It stops by itself after 20 minutes. Result: the folder result/ and one line VERDICT at the end.
# Needs: a compiler, the OpenCL loader and its headers. What is missing comes from Ubuntu with apt-get (only as root).
# Status: 0 equal in two runs and the control is red; 1 a difference; 2 the control is not red; 3 a step failed; 4 no GPU; 124 time limit.
set -u
if [ "${CHIP_TIMED:-}" != 1 ]; then CHIP_TIMED=1 timeout --kill-after=20 1200 bash "$0" "$@"; s=$?; [ $s = 124 ] && echo "VERDICT: STOPPED after 20 minutes"; exit $s; fi
cd "$(dirname "$0")" || exit 3; export PATH="$PATH:/usr/sbin:/sbin"
D=$PWD; rm -rf result; mkdir result; exec > >(tee result/log.txt) 2>&1
echo "start $(date -u '+%F %T') UTC"; grep PRETTY_NAME /etc/os-release; uname -r
sha256sum chip.cl chip_host.c ../reference.py run.sh
for d in /opt/rocm /opt/rocm-*; do [ -f "$d/include/CL/cl.h" ] && { INC="-I$d/include"; break; }; done
for d in /opt/rocm/lib /opt/rocm-*/lib /opt/rocm/opencl/lib; do [ -e "$d/libOpenCL.so" ] && { LIB="-L$d -Wl,-rpath,$d"; break; }; done
need=""
command -v gcc > /dev/null || need="$need gcc libc6-dev"
command -v python3 > /dev/null || need="$need python3"
[ -n "${INC:-}" ] || [ -f /usr/include/CL/cl.h ] || need="$need opencl-c-headers"
[ -n "${LIB:-}" ] || ldconfig -p | grep -q 'libOpenCL\.so ' || need="$need ocl-icd-opencl-dev"
if [ -n "$need" ]; then
  [ "$(id -u)" = 0 ] || { echo "missing:$need"; echo "VERDICT: FAILED, run as root or install these packages"; exit 3; }
  echo "install:$need"; export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq && apt-get install -y -qq --no-install-recommends $need > result/apt.txt 2>&1 || { tail -3 result/apt.txt; echo "VERDICT: FAILED at apt-get"; exit 3; }
fi
if command -v rocminfo > /dev/null; then rocminfo 2>/dev/null | grep -E 'Marketing Name|^ *Name: *gfx|Runtime Version' | sort -u; fi
[ -f /opt/rocm/.info/version ] && echo "ROCm $(cat /opt/rocm/.info/version)"
gcc -std=c11 -O2 -Wall -Wextra ${INC:-} chip_host.c -o result/chip_host ${LIB:-} -lOpenCL || { echo "VERDICT: FAILED at gcc"; exit 3; }
one() { mkdir -p "result/$1"; ( cd "result/$1" && ../chip_host "$D/chip.cl" "$2" > device.txt 2> error.txt ); s=$?
  [ $s = 0 ] || { cat "result/$1/error.txt"; [ $s = 4 ] && { echo "VERDICT: NO GPU, nothing was measured"; exit 4; }; echo "VERDICT: FAILED, status $s"; exit 3; }; }
one run1 test; cat result/run1/device.txt; one run2 test; one control control
bad=0; for r in run1 run2; do for t in dot matvec; do python3 -I ../reference.py check "$r" $t "result/$r/$t.txt" || bad=1; done; done
red=0; for t in dot matvec; do python3 -I ../reference.py check control $t "result/control/$t.txt" || red=$((red + 1)); done
echo "end $(date -u '+%F %T') UTC"
[ $red = 2 ] || { echo "VERDICT: INVALID, the control is not red ($red of 2), so an equal result proves nothing"; exit 2; }
[ $bad = 0 ] || { echo "VERDICT: DIFFERENT"; exit 1; }
echo "VERDICT: EQUAL in two runs, control red, on $(grep -m1 '^device' result/run1/device.txt)"
