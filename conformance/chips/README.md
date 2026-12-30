# One result on many chips: two integer tests

Two small programs run on different processors, graphics chips and accelerators. Each chip has to give the same words as the CPU, bit for bit.
The inputs come from a formula, so no data file is needed, and [`reference.py`](reference.py) computes the expected words with Python alone.

| Test | What it calculates | SHA-256 of the result |
|---|---|---|
| `dot` | 1,024 products of 32-bit integers modulo 2^32, and their sum (170297344) | `e07917277bab4000de3964cf866be12303841e1f78237a7f4643ab0623207d54` |
| `matvec` | a matrix of 256 by 512 weights of 16 bits times a vector of 512 values of 32 bits, 256 sums modulo 2^32 | `e751fa4bb076760f1915f71ca60b0fe58f480af5fbc6a6f8302a742314846b00` |

The hash covers the 1,024 products or the 256 sums as 32-bit words with the lowest byte first. The sum of `dot` is compared by its value.

## Results

Every row: both hashes equal in two runs, and the control red. The control is the same program with an add in place of the multiply: every word has
to be different from the reference. A row without a red control would prove nothing.

| Chip | Real, emulated or simulated | Whose code | Version | Date |
|---|---|---|---|---|
| CPU, x86-64 | real | the MIND program itself, native and MLIR back end | mindc 0.10.8 | 26 December 2026 |
| AMD Instinct MI350 series GPU (gfx950), offered as MI350X by the rental service | real | hand-written OpenCL kernel | ROCm 7.2.4, driver 3581.0 | 26 December 2026 |
| NVIDIA H100 GPU (80 GB HBM3) | real, rented machine | hand-written OpenCL kernel | driver 595.112.07, OpenCL 3.0 CUDA | 26 December 2026 |
| Intel UHD Graphics GPU (0x46d1, N100) | real | hand-written OpenCL kernel | Intel OpenCL driver 23.43.027642, in WSL 2 | 26 December 2026 |
| Qualcomm Snapdragon X2 Elite NPU (Hexagon v81) | real, [device cloud of the vendor](https://aihub.qualcomm.com) | hand-written integer model in ONNX, with split numbers (note 1) | QAIRT 2.51.0, onnx opset 13 | 26 December 2026 |
| Qualcomm Snapdragon 8 Elite Gen 5 for Galaxy NPU (Hexagon v81), in a Samsung Galaxy S26 | real, [device cloud of the vendor](https://aihub.qualcomm.com) | hand-written integer model in ONNX, with split numbers (note 1) | QAIRT 2.51.0, onnx opset 13 | 26 December 2026 |
| Qualcomm Snapdragon 8 Elite Gen 6 NPU (Hexagon v85), reference device of the vendor | real, [device cloud of the vendor](https://aihub.qualcomm.com) | hand-written integer model in ONNX, with split numbers (note 1) | QAIRT 2.51.0, onnx opset 13 | 26 December 2026 |
| Qualcomm Snapdragon 8 Gen 3 NPU (Hexagon v75), in a Samsung Galaxy S24 | real, [device cloud of the vendor](https://aihub.qualcomm.com) | hand-written integer model in ONNX, with split numbers (note 1) | QAIRT 2.51.0, onnx opset 13 | 26 December 2026 |
| Qualcomm SA8775P NPU (Hexagon v73), a chip for cars, development platform of the vendor | real, [device cloud of the vendor](https://aihub.qualcomm.com) | hand-written integer model in ONNX, with split numbers (note 1) | QAIRT 2.51.0, onnx opset 13 | 26 December 2026 |
| IBM Z (s390x), big-endian CPU | emulated | the MIND program itself, through LLVM | mindc 0.10.8, LLVM 20.1.8, QEMU 8.2.2 | 26 December 2026 |
| RISC-V 64 CPU | emulated | the MIND program itself, through LLVM | mindc 0.10.8, LLVM 20.1.8, QEMU 8.2.2 | 26 December 2026 |
| POWER CPU (ppc64le) | emulated | the MIND program itself, through LLVM | mindc 0.10.8, LLVM 20.1.8, QEMU 8.2.2 | 26 December 2026 |
| Tenstorrent Wormhole | simulated, simulator of the vendor | hand-written kernels | tt-metalium 0.84.0, ttsim v1.20.0 | 26 December 2026 |
| Tenstorrent Blackhole | simulated, simulator of the vendor | hand-written kernels | tt-metalium 0.84.0, ttsim v1.20.0 | 26 December 2026 |
| FPGA module in Verilog | simulated | hand-written Verilog | Verilator 5.020 | 26 December 2026 |

Note 1: measured on the Snapdragon X2 Elite, this NPU does not wrap a 32-bit product that is too large, and its sum of 32-bit integers is exact only up
to 2^24. The direct form of the test, without a split, is not equal there. So the model splits each number into four bytes and sums groups of 64 products
on the NPU. The CPU adds the sums of the groups and joins the four parts modulo 2^32. The same model runs on each Qualcomm device of the table. A row
counts only when the profile of the vendor shows every layer on the NPU. The folder [`qualcomm`](qualcomm) has the words of each run and of each control.

The published result with one SHA-256 on CPU, GPU, TPU and NPU is [another program and another record](https://star.ga/research/naes-t1):
one MIND program that plays 25 games. So TPUs are not in this table.

## What the table does not say

- "Hand-written" means that `mindc` did not write the code of that chip. For those chips the table shows that the arithmetic of the chip can give
  the bits of the CPU. A back end of `mindc` for them is a separate step.
- "Emulated" and "simulated" results are not results of a real chip.
- The table holds two integer tests. It says nothing about another program, about floating point or about speed.
- On the emulated CPUs, `mindc` writes the program as MLIR text and LLVM makes the machine code. The two functions that print a number are C
  ([`emulated/print.c`](emulated/print.c)). Both programs calculate with values only: they do not read the bytes of a stored word.

## Run it

| Folder | Command | Needs |
|---|---|---|
| [`opencl`](opencl) | `bash opencl/run.sh` | an OpenCL 1.2 GPU with its driver, gcc |
| [`qualcomm`](qualcomm) | `python3 qualcomm/run.py DEVICE OS OUTDIR` | an account at the device cloud of the vendor; the Python packages qai-hub, onnx and numpy |
| [`emulated`](emulated) | `MINDC=/path/of/mindc bash emulated/run.sh` | mindc, LLVM and MLIR 20, QEMU, three C libraries (list in the script) |
| [`verilog`](verilog) | `bash verilog/run.sh` | Verilator, g++ |
| [`tenstorrent`](tenstorrent) | `bash tenstorrent/run.sh libttsim_wh.so libttsim_bh.so` | the tt-metalium packages and the simulator |
| CPU | `mindc build dot.mind --out dot && ./dot > dot.txt && python3 reference.py check cpu dot dot.txt` | mindc |

Each script runs both tests two times, runs the control, and ends with one line that starts with `VERDICT`. It ends with status 0 only when all results
are equal and each control is red. With no device the OpenCL script says `NO GPU` and measures nothing.

In a container the OpenCL loader can miss the NVIDIA driver. On the H100 machine of the table this line was needed before the test:
`mkdir -p /etc/OpenCL/vendors && echo libnvidia-opencl.so.1 > /etc/OpenCL/vendors/nvidia.icd`.
