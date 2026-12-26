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

# Tensor Library

The `std::tensor` module provides the core primitives for N-dimensional array construction and linear algebra.

This page is informative. The normative tensor functions and their signatures are in
[Standard Library](../spec/v1.0/stdlib.md#tensor-module).

## Status

**Shipped in v0.10.0:**
- Dense tensor literals and elementwise operations on them inside a function (`a + b`, `a * b`). With release 0.10.8 a
  function with a tensor in its result type passes the type check, and a build refuses it by name.
- Determinism tier: int/Q16 are byte-identical across the proven CPU substrates
  (x86 == ARM); scalar `f32`/`f64` elementwise ops run on the strict no-FMA path
  bit-exact, run-to-run bit-identical, and verified byte-identical across those
  substrates (x86_64 + ARM64) on real hardware (CPU measured); GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026).

**Reductions:** the specification requires `sum`, `mean`, `prod`, `dot`, `matmul` and `conv2d` to be bit-exact, each in
its [order of a sum](../spec/v1.0/ir.md#order-of-a-sum) or the order that its entry gives. The change log of release
0.10.8 records that every float sum of the compiler adds in one order on every target.

**Release 0.10.8:** `mindc check` accepts calls of `ones`, `matmul`, `relu`, `sigmoid`, `exp`, `sum`, `mean` and
`reshape`.

**Planned in the reference compiler:** the other functions of the specification, among them `zeros`, `softmax`,
`transpose` as a call, and `randn`.

## Spectral Operations (Proposed; not in Core v1)

### `fft`
```text
// Not Core v1 source: a signature with no body, as an API list
fn fft(signal: Tensor) -> Tensor
```
Computes the 1D Fast Fourier Transform.
- **Real input** `[N]`: Returns complex tensor `[N/2+1, 2]` (real, imaginary pairs).
- **Complex input** `[N, 2]`: Returns complex tensor `[N, 2]`.

**Complexity:** O(N log N).

**Backend dispatch:**
| Backend | Library |
|---------|---------|
| CUDA | cuFFT |
| ROCm | rocFFT |
| Metal | vDSP / custom Cooley-Tukey shader |
| WebGPU | WGSL radix-2 Cooley-Tukey |

### `fft2d`
```text
// Not Core v1 source: a signature with no body, as an API list
fn fft2d(signal: Tensor) -> Tensor
```
Computes the 2D Fast Fourier Transform.
- **Real input** `[H, W]`: Returns complex tensor `[H, W/2+1, 2]`.
- **Complex input** `[H, W, 2]`: Returns complex tensor `[H, W, 2]`.

**Complexity:** O(H * W * log(H * W)).

### `ifft`
```text
// Not Core v1 source: a signature with no body, as an API list
fn ifft(spectrum: Tensor) -> Tensor
```
Computes the inverse 1D FFT with automatic 1/N normalization.
- **Complex input** `[N, 2]`: Returns complex tensor `[N, 2]` or real tensor `[N]`.

Guarantees: `ifft(fft(x)) == x` (within floating-point precision).

**Complexity:** O(N log N).

## Activation functions

`relu`, `sigmoid` and `softmax` are specified in
[Activation functions](../spec/v1.0/stdlib.md#activation-functions).

## Construction, linear algebra and shapes

See [Construction](../spec/v1.0/stdlib.md#construction), [Linear algebra](../spec/v1.0/stdlib.md#linear-algebra)
and [Shape operations](../spec/v1.0/stdlib.md#shape-operations). A call has no prefix: write `zeros([2])`, not
`tensor.zeros([2])`. `matmul` takes operands of rank 2 or more.

`randn(shape, seed)` is a proposed function that is not in the Core v1 list. It fills a tensor with deterministic
random values from a standard normal distribution N(0, 1). The seed determines the random stream;
identical seeds produce identical results (determinism across substrates).

## Example

```mind
fn low_pass(signal: Tensor<f64, [8]>, mask: Tensor<f64, [8]>) -> Tensor<f64, [8]> {
    return signal * mask;
}
```
