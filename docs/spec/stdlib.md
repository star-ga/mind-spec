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

# Standard Library (Core APIs)

This page is a short summary. The normative text, with every signature, is
[Standard Library](../../spec/v1.0/stdlib.md).

## Module map

| Module | Purpose | Examples |
| ------ | ------- | -------- |
| [`core`](../../spec/v1.0/stdlib.md#core-module) | Types, assertions, `Option` and `Result` | `assert`, `panic`, `Some`, `None`, `Ok`, `Err` |
| [`math`](../../spec/v1.0/stdlib.md#math-module) | Scalar math, elementwise on tensors | `abs`, `sqrt`, `sin`, `cos`, `exp`, `log` |
| [`tensor`](../../spec/v1.0/stdlib.md#tensor-module) | Tensor construction and algebra | `zeros`, `ones`, `eye`, `matmul`, `transpose` |
| [`diff`](../../spec/v1.0/stdlib.md#diff-module) | Differentiation entry points, not in Core v1 | `grad`, `jacobian`, `vjp`, `jvp` |
| [`io`](../../spec/v1.0/stdlib.md#io-module) | Console output for debugging | `print`, `println`, `eprint`, `eprintln`, `debug` |

The entities of these modules are available without an import. Core v1 writes a gradient with the attribute
[`#[grad(g, p)]`](../../spec/v1.0/autodiff.md#source-form-the-gradient-attribute).

The [pure-MIND standard surface](../../spec/v1.0/stdlib.md#pure-mind-standard-surface-rfc-0005-normative) adds
`std.vec`, `std.string`, `std.map` and `std.io`, written in MIND. The reference implementation keeps the `std/` modules
in the compiler repository, [`star-ga/mind`](https://github.com/star-ga/mind) (informative).

## Determinism

The [numeric precision](../../spec/v1.0/stdlib.md#numeric-precision) section is normative. Scalar `+ - * /` and square
root, and `sum`, `mean`, `prod`, `dot`, `matmul` and `conv2d`, are bit-exact. Transcendental functions have a stated
tolerance. One MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result,
https://star.ga/research/naes-t1, as read on 1 December 2026).

---

[ Back to Spec Index](index.md)
