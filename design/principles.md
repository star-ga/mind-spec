<!--
MIND Language Specification — Community Edition

Copyright 2025 STARGA Inc.
Licensed under the Apache License, Version 2.0 (the “License”);
you may not use this file except in compliance with the License.
You may obtain a copy of the License at:
    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an “AS IS” BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Design Principles (Informative)

These principles guide the evolution of the MIND language and inform the normative requirements in
[`spec/v1.0`](../spec/v1.0/overview.md). They are intended to remain stable across specification
revisions. References to supporting discussion in the compiler repository are included for context.

## Clarity first

Language features SHOULD prioritise clarity of expression for both human readers and tooling. Syntax
that introduces ambiguity or relies on implicit behaviour is discouraged unless accompanied by
comprehensive diagnostics and formatter support. See the implementation commentary in
[`star-ga/mind/docs/mindcraft/fmt.md`](https://github.com/star-ga/mind/blob/main/docs/mindcraft/fmt.md).

## Differentiation as a first-class concern

Automatic differentiation is central to MIND. Language features MUST preserve differentiability where
possible and provide explicit escape hatches when not. Compiler passes SHOULD surface derivative
information for inspection and debugging. See [`star-ga/mind/docs/autodiff.md`](https://github.com/star-ga/mind/blob/main/docs/autodiff.md).

## Determinism is load-bearing

Compiled output MUST be bit-identical given identical source and toolchain. This is not merely a
quality property — it is the foundation of the evidence-chain attestation surface and the self-host
convergence proof. The **native-ELF backend** (the pure-MIND native emitter in
`examples/mindc_mind`; it is reached through
`mindc build --backend native` since `52bd6d3b` and is the default backend of `mindc build` since v0.10.3) is the normative self-host target precisely because its
output is a pure function of the source image it is given (the user sources plus the seed
standard-library modules, in the fixed order of the committed std manifest;
determinism-by-construction); the MLIR-text backend is a downstream-interchange path for ecosystem
interoperability and exotic-chip reach. Both paths MUST produce deterministic output on a given
host; cross-substrate bit-identity is additionally required for integer/Q16.16 computations and — as
of the 2026-07-05 hardware verification — for scalar IEEE-754 `f64`/`f32` arithmetic (+ − × ÷ √)
on the strict no-FMA path, both proven byte-identical across x86_64 (AVX2) and ARM64 (NEON) (CPU measured). GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026).
`sum`, `mean`, `prod`, `dot`, `matmul` and `conv2d` are bit-exact too, each in its [order](../spec/v1.0/ir.md#order-of-a-sum).
The tolerance for transcendental functions stands in [the standard library](../spec/v1.0/stdlib.md)
(see also `spec/v1.0/ir-stability.md` and `determinism.md`).

## Predictable performance

Program performance SHOULD be predictable from surface-level constructs. Optimisations MAY reorder
expressions but MUST respect observable semantics and differentiation invariants. Guidance on
performance tuning lives in [`star-ga/mind/docs/performance.md`](https://github.com/star-ga/mind/blob/main/docs/performance.md).

## Stability with room for evolution

Specification revisions SHOULD be backwards compatible whenever possible. When breaking changes are
necessary, they MUST be introduced through the RFC process described in
[`design/rfc-process.md`](./rfc-process.md) and accompanied by migration guidance.

## Open ecosystem

The specification and reference implementation evolve in the open. Tooling authors SHOULD be able to
consume the canonical IR and participate in the RFC process without proprietary constraints.
