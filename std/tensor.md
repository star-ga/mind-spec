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

## Status

**Shipped in v0.10.0:**
- Dense tensor literals: `let x: tensor<f32[3]> = [1.0, 2.0, 3.0]`
- Elementwise operations in functions: `a + b`, `a * b`, `relu(a)`
- Tensor-returning functions: `fn f() -> tensor<f32[3]> { ... }`
- Determinism tier: int/Q16 are byte-identical across the proven CPU substrates
  (x86 == ARM); scalar `f32`/`f64` elementwise ops run on the strict no-FMA path
  bit-exact, run-to-run bit-identical, and verified byte-identical across those
  substrates (x86_64 + ARM64) on real hardware (CPU measured); GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026);
  cross-substrate byte-identity for `f32`/`f64` **reductions** (ordered-reduction
  support) is Phase 13.6 roadmap

**Planned (Phase 11):**
- Deterministic intrinsics: `zeros`, `ones`, `matmul`, `softmax`, `transpose`, `randn`
- Inter-function tensor arguments (cross-function tensor ABI)
- Full cross-substrate byte-identity for f32 via ordered reductions

## Constructors (Planned)

### `zeros`
```text
// Not Core v1 source: a signature with no body, as an API list
fn zeros(shape: [i64]) -> Tensor
```
Allocates a new contiguous tensor of the specified shape, initialized with 0.0.

### `ones`
```text
// Not Core v1 source: a signature with no body, as an API list
fn ones(shape: [i64]) -> Tensor
```
Allocates a new contiguous tensor initialized with 1.0.

## Operations (Planned)

### `matmul`
```text
// Not Core v1 source: a signature with no body, as an API list
fn matmul(a: Tensor, b: Tensor) -> Tensor
```
Performs matrix multiplication. Supports broadcasting.
**Complexity:** O(M * N * K).

## Spectral Operations (Planned Phase 11+)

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

## Activation Functions (Planned Phase 11)

### `softmax`
```text
// Not Core v1 source: a signature with no body, as an API list
fn softmax(logits: Tensor, axis: i64) -> Tensor
```
Computes softmax normalization over the specified axis.
- **Input:** tensor of any floating-point dtype
- **Output:** tensor with same shape, values in [0, 1], sum over axis = 1.0

**Complexity:** O(N) where N = product of dimensions.

### `transpose`
```text
// Not Core v1 source: a signature with no body, as an API list
fn transpose(a: Tensor, axes: [i64]) -> Tensor
```
Permutes tensor dimensions according to the axis order.
- **Input:** tensor of shape S = [d₀, d₁, ..., dₙ]
- **axes:** permutation [i₀, i₁, ..., iₙ] where each iⱼ ∈ [0, n]
- **Output:** tensor with shape [S[i₀], S[i₁], ..., S[iₙ]]

**Complexity:** O(N) where N = product of shape.

### `randn`
```text
// Not Core v1 source: a signature with no body, as an API list
fn randn(shape: [i64], seed: i64) -> Tensor
```
Allocates a tensor of the specified shape filled with deterministic random values
from a standard normal distribution N(0, 1). The seed determines the random stream;
identical seeds produce identical results (determinism across substrates).

### Example: Frequency-domain filtering
```mind
import std.tensor;

fn low_pass_filter(signal: Tensor, cutoff: i64) -> Tensor {
    let spectrum = tensor.fft(signal);
    let n = spectrum.shape[0];
    let mut mask = tensor.zeros([n, 2]);
    // Keep frequencies below cutoff
    let mut i = 0;
    while i < cutoff {
        mask[i] = tensor.ones([2]);
        mask[n - 1 - i] = tensor.ones([2]);
        i = i + 1;
    }
    return tensor.ifft(spectrum * mask);
}
```
