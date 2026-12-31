<!--
MIND Language Specification — Community Edition

Copyright 2025 STARGA Inc.
Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at:
    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Performance and Benchmarks (Informative)

This chapter defines performance characteristics, benchmark methodology, and optimization guidance for MIND Core v1.0 implementations. While semantics are normative, performance targets are **informative** and serve as implementation quality guidelines.

> **Honest claim boundary (read first).** The measured "×-faster" numbers later in this chapter
> are **front-end compile-latency** comparisons (MIND parse+typecheck+IR vs other systems'
> compilation paths) — they are NOT runtime execution-speed claims. On the runtime side, the
> reference implementation's **proven** wins are limited to the hand-lowered deterministic
> **integer GEMM/FFT intrinsics**; no general "faster than X language" runtime claim is made, and
> a general-codegen baseline against `clang`/`rustc -O3` has not yet been published (roadmap).
> The crypto/protocol primitive modules are correctness-first and carry **no** performance claim.

## Performance philosophy

MIND prioritizes **correctness and determinism** over raw performance. However, production-grade implementations SHOULD achieve competitive performance with established frameworks (PyTorch, JAX, TensorFlow) for equivalent operations.

### Design principles

1. **Zero-cost abstractions**: High-level tensor operations compile to efficient low-level code
2. **Predictable performance**: No hidden allocations, implicit broadcasts are explicit
3. **Transparent trade-offs**: Users control memory layout, fusion, and parallelism
4. **Baseline efficiency**: Even unoptimized code should be within 2-5× of hand-tuned equivalents

## Determinism tiers

MIND defines **three independently verifiable determinism tiers**. Each tier addresses a different audit consumer; each is independently observable; an implementation may satisfy any subset, but conformance to a higher tier never weakens a lower tier.

### Tier 1 — Build determinism (REQUIRED)

Same MIND source bytes → byte-identical compiled artifact (MLIR IR text, `mic@1` textual form, and final cdylib/AOT object) across runs, machines, operating systems, and time. Verified by SHA-256 of the produced artifacts.

A conforming compiler MUST satisfy Tier 1 unconditionally. The reference implementation closes this requirement at the **bootstrap fixed-point**: the pure-MIND mindc compiles its own source byte-identically to the bootstrap-Rust reference, demonstrably reproducible.

### Tier 2 — Within-substrate runtime determinism (REQUIRED in `deterministic` mode)

Same input bytes + same hardware + same selected code path → byte-identical output bytes, every invocation. IEEE 754-2008 strict for floating-point operations (including FMA). No threading non-determinism: deterministic mode disables work-stealing, and no mode changes the [order of a sum](./ir.md#order-of-a-sum). This is the `RuntimeConfig::deterministic = true` default mode.

Within Tier 2 there is a **scalar strict sub-mode** that is additionally cross-substrate-eligible: scalar `f64`/`f32` arithmetic (+ − × ÷ √) is lowered with **no FMA-contraction, no fast-math, no reassociation, and fixed source order**. Because these scalar operations are correctly-rounded under IEEE-754, this sub-mode is run-to-run bit-identical today and is **verified byte-identical across x86_64 (AVX2) and ARM64 (NEON) on real hardware** (CPU measured) by the `cross_substrate` gate (scalar-`f64` arithmetic chain, `scalar-float-f64`; the gate's Lorenz workload, `lorenz-q16`, is integer Q16.16, not `f64`). GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026). FMA-contracted lowering remains available for within-substrate Tier 2, never for a tensor operation, but is not cross-substrate-eligible.

**Implementation evidence (informative).** The same gate carries two vector kernels on the strict path, a length-4093 `f32` dot product and a 64×64 `f32` matrix-vector product, each lowered with unfused multiply and add and a fixed-order lane fold; both have committed matching AVX2 and NEON output hashes ([compiler RFC 0015 §5A.3](https://github.com/star-ga/mind/blob/main/docs/rfcs/0015-cross-substrate-bit-identity.md#5a3-committed-reference-hashes-the-load-bearing-constants), `c8efcf9a`). After v0.10.2 it also gained ten scalar-`f64` quantitative-finance workloads (`545ed80c`, `82e34947`; v0.10.3), each hashing one exported MIND kernel over eight fixed inputs, whose floating-point arithmetic is + − × ÷ and `sqrt` in fixed source order (some kernels also use comparisons, `max`, integer loop counts, and in the Monte Carlo kernel an integer LCG with integer-to-`f64` conversion), with committed equal AVX2 and NEON hashes whose NEON values the maintainers record as verified on aarch64 hardware. This is evidence for those kernels and programs on the compiled MLIR path only; it is not evidence for general vector reductions or for compiler-provided transcendentals. GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026); that result is for one program, not for every operation.

Within Tier 2, **opt-in SIMD fast paths** (e.g. mind-blas Track A) are within-substrate deterministic by construction: a fixed input on a fixed CPU evaluating a fixed code path produces a fixed output. A fast path of a floating-point sum or of `prod` MUST give the bits of the [order of a sum](./ir.md#order-of-a-sum).

### Tier 3 — Cross-substrate Q16.16 bit-identity (OPTIONAL, substrate-thesis tier)

Q16.16 fixed-point operations produce **byte-identical results** across the **proven substrate set (CPU measured): x86 CPU and ARM CPU** (the cross-substrate bit-identity gate, gate #57, is single-host x86 + ARM). Verified by SHA-256 over the concatenated `(operation_id, q16_output)` stream for a fixed conformance corpus. GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026). Inclusion of STARGA's commercial MIND backends and of photonic substrates in the conformance corpus of this gate is **aspirational** and is roadmap.

Tier 3 is defined over the Q16.16 path because:
- Integer-domain SIMD reduction is associative; SIMD fast paths produce identical byte sequences to scalar reference at every input length.
- Floating-point addition is **not** associative, so each `f32`/`f64` sum or product that [Order of a sum](./ir.md#order-of-a-sum) names MUST have one order on every target. The two fixed-order strict `f32` kernels named under Tier 2 (the length-4093 dot product and the 64×64 matrix-vector product) carry committed matching AVX2 and NEON hashes; that is evidence for those kernels, not a claim about other reductions. Separately, **scalar** `f64`/`f32` arithmetic (+ − × ÷ √) is correctly-rounded and runs on the strict no-FMA path run-to-run bit-identical and verified byte-identical across x86_64 + ARM64 (CPU measured: x86 == ARM) on real hardware; GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026) — do not read this line as a claim that scalar float determinism is unavailable.
- The Q16.16 path is the substrate-bridge across the proven CPU substrates (CPU measured: x86 + ARM; GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026)), and is the intended bridge to future fixed-precision GPU and photonic support in STARGA's commercial MIND backends (roadmap).

A conforming implementation MAY opt out of Tier 3 entirely (no Q16.16 path). An implementation that ships a Q16.16 path MUST satisfy Tier 3 across all advertised substrates, verified by the conformance corpus.

### Tier interaction summary

| Tier | Scope | Claim | Verification |
|---|---|---|---|
| 1 | Compilation | Same source → same artifact | SHA-256 of build output |
| 2 | Runtime, within substrate | Same input + same code path → same output | Repeated-invocation hash match |
| 3 | Runtime, across substrates | Q16.16 output byte-identical across proven CPU substrates (CPU measured: x86 + ARM); GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026); GPU coverage of the Q16.16 conformance corpus and photonic coverage are roadmap | SHA-256 of conformance corpus output |

Tier 3 implies Tier 2 for the Q16.16 path; Tier 2 implies nothing about Tier 3; Tier 1 is orthogonal to both.

## Benchmark methodology

### Benchmark categories

Core v1.0 benchmarks fall into three categories:

**1. Microbenchmarks** (operation-level)
- Single tensor operations: matmul, conv2d, reductions
- Measure throughput (GFLOP/s), latency (μs), memory bandwidth utilization
- Compare against BLAS/cuBLAS, Eigen, NumPy

**2. Kernel benchmarks** (algorithm-level)
- Common ML kernels: softmax, layer_norm, attention
- Measure end-to-end latency including memory transfers
- Compare against PyTorch/JAX equivalents

**3. Model benchmarks** (application-level)
- Full model inference/training: an image classifier, a text generator, a text encoder
- Measure samples/second, time-to-accuracy, memory footprint
- Compare against production frameworks

### Measurement protocol

**Hardware**:
- **CPU**: Intel Xeon (SKX or newer), AMD EPYC, ARM Neoverse
- **GPU**: NVIDIA A100, V100; AMD MI250X
- **Memory**: Representative of deployment (16GB laptop, 128GB server)

**Methodology**:
- Warmup: 10 iterations to prime caches
- Measurement: 100+ iterations, report median and 95th percentile
- Precision: f32 (default), f16 (GPU), bf16 (TPU)
- Input sizes: Small (1KB), medium (1MB), large (1GB)

**Reproducibility**:
- Fixed random seed for initialization
- CPU pinning / GPU device isolation
- Controlled frequency scaling (disable turbo boost for variance reduction)

## Performance targets

### Microbenchmark targets (f32, CPU)

These are design targets, not measurements.

| Operation | Input Size | Target Throughput |
|-----------|------------|-------------------|
| Dense matmul | [1024, 1024] @ [1024, 1024] | >500 GFLOP/s |
| Batched matmul | [32, 512, 512] @ [32, 512, 512] | >300 GFLOP/s |
| Conv2d (NHWC) | [16, 224, 224, 3] * [64, 7, 7, 3] | >200 GFLOP/s |
| Elementwise add | [1M] + [1M] | >10 GB/s bandwidth |
| Reduction sum | sum([1M], axis=0) | >5 GB/s |

### Microbenchmark targets (f32, GPU A100)

These are design targets, not measurements.

| Operation | Input Size | Target Throughput |
|-----------|------------|-------------------|
| Dense matmul | [4096, 4096] @ [4096, 4096] | >15 TFLOP/s |
| Batched matmul | [128, 1024, 1024] @ [128, 1024, 1024] | >12 TFLOP/s |
| Conv2d (NHWC) | [64, 224, 224, 3] * [64, 7, 7, 3] | >8 TFLOP/s |
| Elementwise add | [10M] + [10M] | >1 TB/s bandwidth |
| Reduction sum | sum([10M], axis=0) | >500 GB/s |

**Notes**:
- Targets are for **unoptimized baseline** implementations
- GPU targets assume Tensor Cores disabled (f32 mode)

### Measured deterministic-BLAS results (informative)

The reference toolchain ships a **deterministic integer GEMM** whose output is
byte-identical across runs and across the x86 / ARM substrates (CPU measured; Determinism Tier 3; GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026)),
verified by the cross-substrate bit-identity gate. Unlike vendor BLAS, every result is
reproducible bit-for-bit — that determinism is the load-bearing property. The integer-path
throughput numbers below are measured supporting evidence, not a performance headline.
Measured on commodity 2026 hardware:

| Path | Shape / dtype | Result | Baseline | Conditions |
|------|---------------|--------|----------|------------|
| CPU (int8, x86 VNNI) | 1024³ int8 | ~135 GMAC/s | **~2.0× single-core OpenBLAS f32** (66.6 GMAC/s) | one core pinned, median of repeated runs |
| GPU (int8 tensor core, Ampere) | 4096³ int8 | 35,191 GMAC/s | 1.28× cuBLAS int8 (27,549 GMAC/s) | Ampere-class GPU, byte-exact vs reference |

Both paths are **deterministic by construction** — exact integer accumulation, fixed
tiling, and no atomic reductions — so they reproduce bit-for-bit run-to-run and
device-to-device. This is the property no vendor BLAS (OpenBLAS, cuBLAS, cuBLASLt)
guarantees; the throughput result is supporting evidence that determinism need not cost
performance.

> The CPU figure compares an int8 deterministic kernel against a single-core OpenBLAS f32
> baseline (a standard reference); the GPU figure is a same-datatype comparison (int8 vs
> cuBLAS int8). These are **measured** numbers on the substrates noted, not normative
> targets, and the determinism property — not the speed — is the load-bearing claim.

### Compilation performance

| Metric | Target | v0.2.1 Actual | Notes |
|--------|--------|---------------|-------|
| Parse + typecheck (small) | <100µs | **1.77-4.75 µs** | Single tensor operations |
| Parse + typecheck (1K LOC) | <100ms | TBD | Incremental compilation amortizes cost |
| IR generation | <50ms for 1K LOC | Included above | Single-pass lowering |
| MLIR lowering | <500ms for medium model | TBD | Includes optimization passes |
| End-to-end binary build | <5 sec for ResNet-50 | TBD | Cold build with LLVM backend |
| Incremental rebuild | <1 sec | TBD | For single-function changes |

**v0.2.1 Achievement**: Sub-5µs compilation for typical tensor programs, exceeding original targets by orders of magnitude. v0.2.1 adds audit hardening (C1-C7) with negligible performance impact (338K vs 347K compilations/sec, -2.6%).

## Optimization strategies

### Compiler optimizations

**Automatic**:
- Constant folding: Evaluate compile-time-known tensors
- Dead code elimination: Remove unused operations that cannot make the [defined stop](./memory.md#the-defined-stop)
- Algebraic simplification: `x * 1 → x`, and for integers `x + 0 → x`
- Common subexpression elimination: Deduplicate identical computations

**MLIR-specific**:
- Loop fusion: Combine compatible elementwise ops
- Tiling: Improve cache locality for large tensors
- Vectorization: SIMD for elementwise operations
- Bufferization: Eliminate temporary allocations

**Backend-specific**:
- cuBLAS/cuDNN delegation: Offload to vendor libraries, a [bit-exact](./stdlib.md#numeric-precision) operation only where they give its bits
- Kernel fusion: Combine multiple ops into single GPU kernel
- Memory coalescing: Optimize access patterns for GPU memory

### Manual optimization hints

While MIND avoids explicit performance annotations, users can influence performance via:

**Memory layout**:
```mind
// Prefer row-major for CPU matmul (cache-friendly)
let a: Tensor<f32, [m, k]> = zeros([m, k]);  // Row-major by default

// Prefer NHWC for GPU conv (Tensor Core-friendly)
let x: Tensor<f32, [batch, height, width, channels]> = zeros([batch, height, width, channels]);
```

**Fusion-friendly patterns**:
```mind
// Good: Single fused kernel (map + reduce)
let result = mean(relu(x));

// Suboptimal: Separate kernels with intermediate allocation
let activated = relu(x);
let result = mean(activated);
```

**Batch sizes**:
- CPU: Powers of 2 or multiples of cache line (64 bytes / sizeof(dtype))
- GPU: Multiples of warp size (32) or block size (128-256)

### Metric selection (informative)

When an operation's mathematical contract permits more than one
distance or norm choice, the metric directly affects substrate cost
and cross-substrate determinism. Implementations SHOULD apply the
following preference order whenever the downstream task is not
gradient-coupled to a specific norm:

1. **L∞ (Chebyshev / `max |a_i|`)** — exact in every numeric type,
   no reduction beyond a max-tree, aligns naturally to tile-shape
   constraints. Preferred for ranking and gating where only the
   dominant component matters.
2. **L1 (Manhattan / Σ \|a\_i\|)** — exact in every numeric type
   including fixed-point. No `sqrt`, no transcendentals. Preferred
   for similarity scoring, clustering inner loops, and any
   reduction whose substrate dispatch must remain bit-identical
   across CPU, GPU, and accelerator backends without an additional
   approximation contract.
3. **L2 (Euclidean / sqrt(Σ a\_i²))** — required when an upstream
   operator (e.g. an L2-normalized embedding, an L2-regularized
   loss, a rotation-invariant geometry) depends on Euclidean
   geometry. Implementations using fixed-point arithmetic MUST then
   specify the fixed-point `sqrt` approximation as part of the
   conformance contract and exercise it under the cross-substrate
   determinism harness.

Rationale: in continuous space, L1, L2, and L∞ describe the same
underlying notion at different roundings. On a substrate where
memory is one-dimensional under strides, where threads access in
coalesced groups, and where tile shapes are axis-aligned to cache
lines, the cost metric the hardware exposes is L1 (memory
transactions) and L∞ (tile alignment), not L2 (geometric distance).
Selecting the metric that matches the substrate is a free
performance and determinism win whenever the downstream task does
not require otherwise. Operators whose mathematical definition fixes
the metric (matmul, softmax denominator, layer-norm variance) are
out of scope for this preference.

A secondary rationale applies on thermally-bound substrates: L1 and
L∞ inner loops involve fewer irreversible bit transitions per output
element than the squaring-and-sqrt chain required by L2. At the
Landauer bound (`kT ln 2` per erased bit), this difference is small
in absolute terms but becomes measurable on power-limited or
high-throughput fabrics where cumulative heat — not gate count — is
the binding constraint. Implementations targeting such substrates may
treat L1/L∞ selection as a thermodynamic optimization in addition to
a cycle-count optimization.

### Profiling and analysis

> **Planned, not available.** `mindc` 0.10.9 has none of the options `--profile-passes`, `--mlir-print-ir-after-all` and
> `--llvm-remarks`, and the release holds no program `mind`. This section describes the intended design only. It gives no release date.

**Compiler flags**:
```bash
# Profile IR passes
mind compile --emit-ir --profile-passes input.mind

# MLIR optimization report
mind compile --emit-mlir --mlir-print-ir-after-all input.mind

# LLVM optimization remarks
mind build --llvm-remarks=all input.mind
```

**Runtime profiling**:
```bash
# CPU profiling (perf on Linux)
perf record mind run input.mind
perf report

# GPU profiling (NVIDIA Nsight)
nsys profile mind run --backend=gpu input.mind

# Memory profiling (Valgrind Massif)
valgrind --tool=massif mind run input.mind
```

## Benchmark suite specification

### Standard benchmark suite

> **Planned, not available.** The repository of the reference compiler 0.10.9 has none of the folders `benchmarks/ops/`,
> `benchmarks/kernels/`, `benchmarks/models/` and `benchmarks/training/`. It has other benchmarks today: the programs in `benches/`, for
> example `cargo bench --no-default-features --bench compiler`, and comparison scripts in `benchmarks/`. This section and the next
> two describe the intended design only. They give no release date.

The intended benchmark suite (`benchmarks/` in the star-ga/mind repository) includes:

**1. Core operations** (`benchmarks/ops/`)
- Arithmetic: add, mul, div (element-wise and broadcasting)
- Linear algebra: matmul, batch_matmul, einsum
- Convolution: conv2d (various kernel sizes, strides, padding)
- Reductions: sum, mean, max (all axes)
- Activations: relu, sigmoid, tanh, softmax

**2. Composite kernels** (`benchmarks/kernels/`)
- MLP layer: linear + bias + activation
- Attention: scaled dot-product attention (Q, K, V)
- LayerNorm: normalization + scale + shift
- BatchNorm: batch statistics + normalization

**3. Model inference** (`benchmarks/models/`)
- Vision: ResNet-50, EfficientNet-B0, MobileNetV2
- Text: a generator with 117 million parameters, an encoder with 110 million parameters
- Small models: LeNet-5, a small text encoder

**4. Training** (`benchmarks/training/`)
- Forward + backward + optimizer step
- Measure time-to-accuracy on standard datasets (MNIST, CIFAR-10)

### Running benchmarks (planned, not available)

```bash
# Run full suite (CPU)
cargo bench

# Run specific category
cargo bench --bench ops_matmul

# Run with GPU backend
cargo bench --features=gpu --bench models_resnet50

# Generate comparison report
cargo bench -- --save-baseline main
# (make changes)
cargo bench -- --baseline main
```

### Benchmark output format (planned, not available)

```yaml
benchmark: ops/matmul_f32_1024x1024
hardware:
  cpu: <name and clock>
  cores: <number>
  memory: <size and type>
  os: <name and version>
results:
  throughput: <number> GFLOP/s
  latency_median: <number> ms
  latency_p95: <number> ms
  memory_peak: <number> MB
comparison:
  <library>_<version>: <ratio>x  (<number> GFLOP/s)
```

## Performance regression testing

### CI integration

> **Planned, not available.** No nightly run of a full suite and no public dashboard exist. This list describes the intended design
> only. It gives no release date.

- Benchmark subset runs on every PR (fast microbenchmarks only)
- Full suite runs nightly on dedicated hardware
- Performance regressions >5% trigger alerts
- Results published to dashboard (perf.mindlang.dev)

### Acceptable variance

- Microbenchmarks: ±3% variance tolerated
- Kernel benchmarks: ±5% variance
- Model benchmarks: ±10% variance (more sensitive to system noise)

## Memory footprint

### Runtime memory overhead

These sizes are design targets. They are not measurements.

| Component | Size (Release Build) |
|-----------|----------------------|
| Minimal runtime (no_std) | ~50 KB |
| Standard runtime (CPU) | ~80 KB |
| GPU runtime (CUDA) | ~5 MB (including driver overhead) |
| MLIR/LLVM JIT | ~20 MB (feature-gated) |

### Model memory estimation

```
Total = Weights + Activations + Gradients + Optimizer State

Weights: Σ (param_count × sizeof(dtype))
Activations: Largest intermediate tensor × batch_size
Gradients: Same as weights (if training)
Optimizer state: 2× weights (Adam), 0× (SGD)
```

**Example (ResNet-50, batch=32, f32)**:
- Weights: 25.6M params × 4 bytes = 102 MB
- Activations: ~200 MB (peak during forward pass)
- Gradients: 102 MB
- Adam state: 204 MB
- **Total**: ~608 MB

## Benchmark results of February 2026

This section holds the benchmark results of the reference MIND implementation from February 2026.

> **Benchmark-snapshot version (important).** The figures, tables, and ratios in
> this section were measured on the **v0.2.x reference-compiler benchmark run**
> (February 2026) — that is the version actually exercised by these measurements,
> and the `v0.2.0` / `v0.2.1` labels below denote that historical snapshot, not
> the current toolchain. The **tracked reference compiler is `v0.10.9`** (see
> [`STATUS.md`](../../STATUS.md)). These numbers have not been re-measured against
> `v0.10.9`; they are retained as the last published benchmark snapshot. Treat all
> absolute timings and multipliers as historical and version-pinned to v0.2.x.

### Reference Platform (February 2026)

| Component | Version |
|-----------|---------|
| Platform | Ubuntu 24.04 LTS x86_64 |
| CPU | a commodity x86 CPU |
| GPU | NVIDIA Ampere-class GPU, CUDA 12.8 |
| RAM | 64 GB DDR4 |
| PyTorch | 2.10.0+cu128 |
| JAX | 0.9.0.1 |
| Mojo | 0.26.1.0 |
| MIND | 0.2.1 (release build) |
| Measurement | Rust Criterion benchmarks (in-process, 100 samples, 3-sec warmup, 95% CI) |

### Compilation speed

**MIND v0.2.0 compilation performance** (Rust criterion benchmarks, February 7, 2026):

| Benchmark | Mean (µs) | Range (µs) | Compilations/sec | Description |
|-----------|-----------|------------|-----------------|-------------|
| scalar_math | 1.77 | [1.73, 1.81] | 565,000/sec | Simple arithmetic |
| small_matmul | 2.88 | [2.86, 2.91] | 347,000/sec | [10,20] × [20,30] |
| medium_matmul | 2.82 | [2.81, 2.83] | 355,000/sec | [128,256] × [256,512] |
| large_matmul | 2.84 | [2.81, 2.91] | 352,000/sec | [512,1024] × [1024,512] |
| tensor_ops | 4.75 | [4.71, 4.81] | 210,500/sec | Add, multiply, ReLU chain |
| reductions | 2.92 | [2.86, 2.99] | 342,500/sec | Sum + mean reduction |
| reshape_ops | 2.80 | [2.78, 2.82] | 357,000/sec | Reshape + transpose |

**Version History**:

| Version | scalar_math | matmul ops | Compilations/sec | Key Change |
|---------|-------------|------------|-----------------|------------|
| Baseline (Dec 2025) | 21 µs | 37 µs | ~27,000/sec | Minimal Chumsky parser |
| v0.1.6 | 26 µs | ~55 µs | ~18,000/sec | Full typed tensors |
| v0.1.7 | 26 µs | 45 µs | ~22,000/sec | Parser choice reordering (-18%) |
| v0.1.9 | 26 µs | 45 µs | ~22,000/sec | Lib rename, Windows fixes |
| v0.2.0 | 1.77 µs | 2.84 µs | 347,000/sec | Hand-written recursive descent (15× faster) |
| **v0.2.1** | **1.77 µs** | **2.96 µs** | **338,000/sec** | **Audit-hardened pipeline (C1-C7, -2.6%)** |

**Result, February 2026, MIND v0.2.1**: the **front end** of MIND (parse, type check and IR, with no machine code) was **21,200-95,100× faster** than a **whole** cold-start XLA compilation of JAX 0.9, **35,000-176,000× faster** than the **whole** `torch.compile` pipeline of PyTorch 2.10 on a GPU, and **135,000-458,000× faster** than a **whole** compilation of Mojo 0.26.1 to a native binary. The two sides did not do the same work.

**Records**: the raw times of the JAX side are [public](https://github.com/star-ga/mind/blob/v0.10.9/benchmarks/jax_comparison/jax_coldstart_results.json). The raw times behind the PyTorch GPU table and the Mojo table are not public, so a reader cannot check these two. A new measurement in one scope, from the source to a running program, is planned.

**Front end of MIND v0.2.1 against the whole compile of PyTorch 2.10 on a GPU, February 2026** (raw times not public):

| Benchmark | MIND v0.2.1, front end | PyTorch 2.10 GPU, whole pipeline | Ratio |
|-----------|-------------|------------------|-------|
| scalar_math | 1.77 µs | 99 ms | ~56,000× |
| small_matmul | 2.95 µs | 162 ms | ~55,000× |
| medium_matmul | 2.95 µs | 109 ms | ~37,000× |
| large_matmul | 2.95 µs | 105 ms | ~36,000× |
| simple_mlp | 6.15 µs | 752 ms | ~122,000× |
| conv2d | ~5 µs | 878 ms | ~176,000× |

*Environment: Ubuntu 24.04, Ampere-class GPU, CUDA 12.8, PyTorch 2.10.0+cu128, full cold-start (caches cleared)*

**Front end of MIND v0.2.1 against the whole compile of Mojo 0.26.1, February 2026** (raw times not public):

| Benchmark | MIND v0.2.1, front end | Mojo 0.26.1, whole compile | Ratio |
|-----------|-------------|-------------|-------|
| scalar_math | 1.77 µs | 810 ms | ~458,000× |
| matmul | 2.95 µs | 827 ms | ~280,000× |
| mlp | 6.15 µs | 829 ms | ~135,000× |

*Environment: Ubuntu 24.04, Mojo 0.26.1.0, pixi, `mojo build` (full LLVM compilation)*

**Front end of MIND v0.2.1 against a whole cold-start compile of JAX 0.9, February 2026**:

| Benchmark | MIND v0.2.1, front end | JAX 0.9 cold start, whole compile | Ratio |
|-----------|-------------|-------------------|-------|
| scalar_math | 1.77 µs | 37.5 ms | ~21,200× |
| small_matmul | 2.95 µs | 127.2 ms | ~43,100× |
| medium_matmul | 2.95 µs | 139.7 ms | ~47,400× |
| large_matmul | 2.95 µs | 280.6 ms | ~95,100× |
| simple_mlp | 6.15 µs | 360.5 ms | ~58,600× |

*Environment: Ubuntu 24.04, Ampere-class GPU, CUDA 12.8, JAX 0.9.0.1, cold-start with compilation cache disabled*

**Scope Note**: MIND measures **frontend only** (parse + typecheck + IR). PyTorch measures the full torch.compile() pipeline (FX graph + Inductor + Triton/cuBLAS). Mojo measures full LLVM compilation to native binary. Ratios reflect this scope difference.

> **Methodology caveat (read before quoting any multiplier).** The five-figure
> ratios in this chapter compare MIND's **one-time compile-frontend cost** (a few
> µs, paid once) against a framework's **full-pipeline cold-start compilation** or
> its **per-iteration runtime** cost. They are *not* like-for-like wall-clock
> comparisons of the same work: MIND's measured stage ends at IR emission, whereas
> the baseline figures include backend codegen and/or runtime execution. In
> particular, the amortized-autodiff ratios below divide a single compile against
> **1,000 runtime training iterations** of the baseline. These numbers illustrate
> the *structural* advantage of moving work from runtime to compile time; they are
> informative, scope-dependent, and must always be cited with this caveat.

**Key insight**: MIND compilation time scales with **program complexity** (number of operations), not tensor dimensions — matmul operations compile in ~2.8 µs regardless of matrix dimensions (10×20 to 512×1024). Larger programs scale: medium_mlp (5 ops) = 6.15 µs, large_network (12 ops) = 15.49 µs. v0.2.0's hand-written recursive descent parser delivers 340,000+ compilations per second for simple programs.

### Determinism verification

**Bit-level reproducibility** (SHA256 cryptographic verification):

| Test Program | Runs | Unique Hashes | Deterministic | Reference Hash (first 16) |
|--------------|------|---------------|---------------|---------------------------|
| scalar_math | 10 | 1 | ✅ YES | d5b1d6f8b5b362c2 |
| small_matmul | 10 | 1 | ✅ YES | 89eb85864fb6d568 |
| medium_matmul | 10 | 1 | ✅ YES | c7908ca8ec76a8f7 |
| mlp | 10 | 1 | ✅ YES | a7ffc6f8bf1ed766 |

**Statistics**:
- Total compilations: 40 (4 tests × 10 runs)
- Deterministic tests: 4/4 (100%)
- Hash collision rate: 0%

**Result**: 100% bit-level deterministic compilation verified.

### Compile-time autodiff efficiency

**PyTorch runtime autodiff cost** (per iteration):

| Program | Forward (µs) | Backward (µs) | Total (µs) |
|---------|--------------|---------------|------------|
| simple_quadratic | 12.3 | 51.1 | 63.4 |
| small_mlp | 45.2 | 345.9 | 391.1 |
| matmul_chain | 67.5 | 428.8 | 496.3 |

**One compile of MIND v0.2.1 against 1,000 training steps of PyTorch, February 2026** (not the same work):

| Program | MIND Total (compile, once) | PyTorch Total (1,000 iters) | Structural Ratio |
|---------|----------------------------|-----------------------------|------------------|
| simple_quadratic | ~2 µs (once) | 63,400 µs | 31,700× |
| small_mlp | ~6 µs (once) | 391,100 µs | 65,200× |
| matmul_chain | ~6 µs (once) | 496,300 µs | 82,700× |

> **Caveat:** each ratio divides a **single MIND compile** by **1,000 PyTorch
> runtime iterations** — it measures the structural benefit of compile-time
> (symbolic) autodiff over runtime (tape-based) autodiff, not equal-work
> wall-clock. PyTorch pays its per-iteration cost on every training step; MIND
> pays its autodiff cost once at compile time. The crossover and the absolute
> advantage both scale with iteration count.

**Result, February 2026, MIND v0.2.1**: 1,000 training steps with the runtime autodiff of PyTorch took **~31,700–82,700×** the time of one MIND compile. MIND makes the gradient at compile time, one time. The time of 1,000 MIND training steps is not in this number. The backward times of PyTorch are [public](https://github.com/star-ga/mind/blob/v0.10.9/benchmarks/autograd_comparison/real_autograd_results.json); the raw forward times are not.

## Prior art comparison

> **Caveat:** the "faster" multipliers in the tables below compare MIND's
> **compile-frontend-only** cost against each framework's **full compilation
> pipeline** (or cold-start). They are scope-dependent structural comparisons,
> not equal-work wall-clock benchmarks — see the methodology caveat in the
> Compilation-speed section. All MIND figures are from the v0.2.x benchmark
> snapshot.

### PyTorch 2.10 (TorchInductor/TorchDynamo)

| Feature | PyTorch 2.0 | MIND v0.2.1 | Difference |
|---------|-------------|-------------|------------|
| Compilation Strategy | JIT tracing/scripting | AOT static compilation | MIND compiles before execution |
| Autodiff Method | Runtime tape-based | Compile-time symbolic | MIND generates gradient IR at compile-time |
| Type System | Dynamic typing | Static strong typing | MIND type-checks at compile-time |
| Compilation Time | 99-878 ms (GPU cold-start) | 1.8-15.5 µs (frontend) | MIND v0.2.1 front end 35,000-176,000× faster than the whole pipeline, February 2026 |
| Determinism | Not guaranteed | 100% bit-level | MIND guarantees reproducibility |

### JAX (Google)

| Feature | JAX 0.9 | MIND v0.2.1 | Difference |
|---------|---------|-------------|------------|
| Compilation Backend | XLA (C++) | Custom Rust | Specialized for tensor DSL |
| Compilation Speed | 37.5-360.5 ms (cold-start) | 1.8-15.5 µs (frontend) | MIND v0.2.1 front end 21,200-95,100× faster than the whole compile, February 2026 |
| Autodiff | jax.grad() transforms | Compile-time IR | Zero runtime cost |
| Determinism | Mostly deterministic | Strict mode, checked by `mindc verify` | SHA-256 of the canonical IR |

### Triton

| Feature | Triton | MIND | Difference |
|---------|--------|------|------------|
| Abstraction | GPU kernel language | High-level tensor language | MIND more accessible |
| Autodiff | Manual gradient kernels | Automatic | MIND handles gradients |
| Compilation | JIT (LLVM) | AOT (custom) | MIND compiles before execution |

### Apache TVM

| Feature | TVM | MIND v0.2.1 | Difference |
|---------|-----|-------------|------------|
| Focus | Deploy-time optimization | Compile-time correctness | Different priorities |
| Autodiff | External (relay.gradient) | Built-in | Integrated solution |

### XLA (TensorFlow/JAX Backend)

| Feature | XLA | MIND v0.2.1 | Difference |
|---------|-----|-------------|------------|
| Implementation | C++ (50k+ LOC) | Rust (compact) | Simpler architecture |
| Determinism | Not guaranteed | 100% guaranteed | Production-ready |

**Key differentiation**: No prior art achieves all three of:
1. Sub-100 µs compilation
2. 100% deterministic builds
3. Compile-time autodiff with zero runtime cost

## Future optimizations

Areas for future performance work:

- **Automatic mixed precision**: Dynamic f16/f32 switching
- **Model parallelism**: Tensor sharding across devices
- **Just-in-time compilation**: Specialize kernels for runtime shapes
- **Quantization**: Int8 inference with minimal accuracy loss
- **Sparsity**: Exploit zero values in weights/activations

## References

- [MLPerf Benchmark Suite](https://mlcommons.org/en/benchmarks/)
- [Google Perftools](https://github.com/gperftools/gperftools)
- [NVIDIA Nsight Systems](https://developer.nvidia.com/nsight-systems)
- [Intel VTune Profiler](https://www.intel.com/content/www/us/en/developer/tools/oneapi/vtune-profiler.html)
