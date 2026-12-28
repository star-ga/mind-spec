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

# MIND Language Examples

Small programs for the [Core v1 specification](../spec/v1.0/overview.md). Each file names the chapter
that it shows and the result that it gives.

There are two groups. The programs of the first group build and run with the released compiler. The
examples of the second group show tensor forms of Core v1; the table says how far mindc 0.10.8 takes
each of them.

## Programs that run

Measured with the release binary of mindc 0.10.8 on x86-64 Linux:

| Program | Shows | Back end | Exit status |
|---------|-------|----------|-------------|
| [`basics/first_program.mind`](./basics/first_program.mind) | functions, a loop, integer arithmetic | native and MLIR | 30 |
| [`basics/integer_tensor.mind`](./basics/integer_tensor.mind) | tensor literals and an elementwise sum | MLIR | 9 |
| [`linear_algebra/fixed_point_dot.mind`](./linear_algebra/fixed_point_dot.mind) | a dot product in Q16.16 with exact integers | MLIR | 0 |
| [`ffi/c_bindings.mind`](./ffi/c_bindings.mind) | a call of a C function and a struct with the C layout | MLIR | 0 |

```bash
# The native back end is the default on x86-64 Linux and needs no other tool.
mindc build examples/basics/first_program.mind --out first
./first; echo $?     # 30

# The MLIR back end needs the LLVM tools (mlir-opt, mlir-translate and clang).
mindc build examples/linear_algebra/fixed_point_dot.mind --backend mlir --out dot
./dot; echo $?       # 0
```

[Install mindc](https://mindlang.dev/docs/installation) gives the compiler and the versions of the LLVM tools.

## Tensor examples

`mindc FILE` runs the type check. A build of a function with a tensor in its result type is not in
mindc 0.10.8: it stops with `lower::non_i64_return`.

| Example | Shows | Type check of mindc 0.10.8 |
|---------|-------|----------------------------|
| [`basics/hello_tensor.mind`](./basics/hello_tensor.mind) | tensor literals, elementwise operators, precedence | passes |
| [`basics/reductions.mind`](./basics/reductions.mind) | `sum` and `mean` over all axes, over named axes, with `keepdims` | passes |
| [`basics/broadcasting.mind`](./basics/broadcasting.mind) | scalars, the dotted operators, `expand_dims` | not yet: `expand_dims` |
| [`linear_algebra/matmul.mind`](./linear_algebra/matmul.mind) | matrix products, batches, the identity matrix | not yet: `eye` |
| [`linear_algebra/conv2d.mind`](./linear_algebra/conv2d.mind) | convolution with `Valid` and `Same` padding and strides | not yet: the names `Valid` and `Same` |
| [`autodiff/simple_grad.mind`](./autodiff/simple_grad.mind) | the gradient attribute on scalars and tensors | not yet: a call of the derived function |
| [`autodiff/mlp_backward.mind`](./autodiff/mlp_backward.mind) | a loss, its gradient for four tensors, one training step | not yet: a call of the derived function |

## Core IR examples

These files show the text form of [`grammar-ir.ebnf`](../spec/v1.0/grammar-ir.ebnf).

| File | Shows |
|------|-------|
| [`ir/simple_module.ir`](./ir/simple_module.ir) | inputs, two elementwise operations, outputs |
| [`ir/matmul_module.ir`](./ir/matmul_module.ir) | `MatMul`, `Transpose`, `Dot` |
| [`ir/reduction_module.ir`](./ir/reduction_module.ir) | `Sum` and `Mean` with axes and `keepdims` |
| [`ir/autodiff_output.ir`](./ir/autodiff_output.ir) | a function and the gradient module of it |

## Python

[`ffi/python_embed.py`](./ffi/python_embed.py) shows the planned Python bindings
([FFI chapter](../spec/v1.0/ffi.md#python-bindings)). No Python package is published yet, so this file
does not run.

## Add an example

1. Use only forms of [`language.md`](../spec/v1.0/language.md) and
   [`grammar-syntax.ebnf`](../spec/v1.0/grammar-syntax.ebnf).
2. Name the chapter in a line `Specification reference:`, and write the expected result.
3. Add the file to a table of this page. `python3 -m pytest tools/tests/test_examples.py` checks the
   links, the tables and the old forms that Core v1 refuses.
4. Run the file with the released compiler, and write the result that you measured.
