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

# Standard Library (Normative)

This chapter defines the Core v1 standard library: the set of functions, types, and modules that
conforming implementations MUST provide. The standard library provides high-level interfaces to Core
IR operations and extends them with conveniences for common patterns.

All standard library entities are available without explicit imports unless stated otherwise.

## Module organization

The standard library is organized into five modules:

1. **`core`**: Fundamental types and control flow primitives
2. **`math`**: Scalar mathematical functions (elementwise when lifted to tensors)
3. **`tensor`**: Tensor construction, manipulation, and linear algebra
4. **`diff`**: Automatic differentiation entry points (not in Core v1; Core v1 writes a gradient with the
   attribute `#[grad(g, p1, ..., pk)]`, [Source form](./autodiff.md#source-form-the-gradient-attribute))
5. **`io`**: Minimal console I/O for debugging

Two additive layers sit next to these five normative modules: the
[pure-MIND standard surface](#pure-mind-standard-surface-rfc-0005-normative)
(RFC 0005 — `std.vec` / `std.string` / `std.map` / `std.io` written in MIND on
a fixed intrinsic set), and the informative
[cryptographic & protocol primitive modules](#cryptographic--protocol-primitive-modules-informative--implementation-status)
shipped by the reference implementation.

## `core` module

### Types

- **`unit`**: The unit type `()`, representing no value
- **`bool`**: Boolean type with values `true` and `false`
- **`i8`**, **`i16`**, **`i32`**, **`i64`**: Signed integers of 8, 16, 32 and 64 bits
- **`u8`**, **`u16`**, **`u32`**, **`u64`**: Unsigned integers of 8, 16, 32 and 64 bits
- **`f32`**, **`f64`**: IEEE 754 floating-point (single and double precision)
- **`Option<T>`**: Optional value type
  - Variants: `Some(T)`, `None`
  - Used for values that may or may not be present
- **`Result<T, E>`**: Result type for fallible operations
  - Variants: `Ok(T)`, `Err(E)`
  - Used for operations that may succeed with value T or fail with error E

### Control flow and assertions

- **`assert(condition: bool) -> unit`**
  - Aborts execution with a diagnostic if `condition` is `false`: the
    [defined stop](./memory.md#the-defined-stop)
  - Diagnostic MUST include source location (file, line, column)
  - Implementations MAY include the condition text in the diagnostic

- **`assert(condition: bool, message) -> unit`**, where `message` is a string literal
  - Surface spellings: `assert cond, "message"` (the message operand of the Core v1
    `AssertStatement` production in
    [`grammar-syntax.ebnf`](./grammar-syntax.ebnf)) and the parenthesised
    `assert(cond, "message")`. Both are valid and mean the same; a source
    formatter writes `assert cond, "message";`.
  - Aborts execution if `condition` is `false` (the [defined stop](./memory.md#the-defined-stop)), and the
    diagnostic SHOULD surface `message`
  - In the parenthesised spelling, a pair whose second element is a string
    literal, with no message after it, is the condition and the message, not a
    tuple. A tuple is not a `bool`, so a tuple-typed condition is ill-typed under the signatures above.

  > **Compiler integration update, released in v0.10.3.** In the reference
  > implementation (compiler commit `487dd5c7`) the parser splits
  > `assert(cond, "message")` into the condition and the message, exactly as
  > `assert cond, "message"` spells them; the message is kept as written between
  > the quotes. The commit changes how the parenthesised spelling is parsed; the
  > lowering described next is shared with the bare spelling and is not new. In
  > a compiler built with the `mlir-build` feature (the assert lowering is gated
  > on the default `std-surface` feature), an executable built with the MLIR
  > backend (`--backend mlir`) aborts with SIGABRT when the condition is false and returns normally when it is true; the
  > abort goes through `__mind_assert_fail`, which receives only the message's
  > byte length, so the executable prints no diagnostic of its own: neither the
  > message nor a source location. `mindc test` reports `FAILED` with the
  > message for a false condition. Outside `mindc test` the reference evaluator
  > does not evaluate assert conditions, and the `--backend native` path is not
  > covered by this note. When the whole condition is itself a tuple expression
  > other than that pair, such as `assert(cond, 9)` or a three-element tuple, it
  > is a parse error. `mindc check` and `mindc build` report it under `E1001`,
  > the code the reference uses for any parse error (see the
  > reference-implementation table in [errors.md](./errors.md); there is no
  > dedicated code), while `mindc test` reports the message without a code. For
  > a two-element tuple whose second element is not a string literal the message
  > begins `an assert's second operand must be a string message`; for any other
  > arity it is `an assert condition must be one expression, not a tuple`. The
  > wording is not normative. The check is syntactic only. A tuple inside a
  > further pair of parentheses, such as `assert((cond, "message"))`, and a
  > tuple-valued variable are not rejected, and the reference does not otherwise
  > check at compile time that an assert condition has type `bool`. Such a
  > condition, when the tuple has two or more elements, lowers to a non-zero
  > tuple pointer, which a native MLIR build treats as true. In the published
  > v0.10.2 compiler the parenthesised form parses as an assert of one tuple,
  > which a native MLIR build treats as true, so such an assert never aborts
  > there; on v0.10.2 write `assert cond, "message"`. This note does not change
  > the published v0.10.2 artifact.

- **`panic(message: String) -> !`**
  - Makes the [defined stop](./memory.md#the-defined-stop), whose diagnostic holds `message`
  - Return type `!` (never) indicates this function does not return: where a call diverges is in
    [Bindings and assignment](./language.md#bindings-and-assignment)
  - Message MUST be surfaced to the user/host environment

- **`unreachable() -> !`**
  - Marks code paths that MUST NOT be reached
  - If reached, makes the defined stop with the diagnostic "entered unreachable code"
  - A call diverges where a call of `panic` does

### Pattern matching support

- **`Option<T>::is_some() -> bool`**
- **`Option<T>::is_none() -> bool`**
- **`Option<T>::unwrap() -> T`** (makes the [defined stop](./memory.md#the-defined-stop) on `None`)
- **`Option<T>::expect(message: String) -> T`** (as `unwrap`; the diagnostic of the stop holds `message`)
- **`Option<T>::unwrap_or(default: T) -> T`**
- **`Result<T, E>::is_ok() -> bool`**
- **`Result<T, E>::is_err() -> bool`**
- **`Result<T, E>::unwrap() -> T`** (makes the defined stop on `Err`)
- **`Result<T, E>::expect(message: String) -> T`** (as `unwrap`; the diagnostic of the stop holds `message`)
- **`Result<T, E>::unwrap_or(default: T) -> T`**

## `math` module

Scalar mathematical functions. When applied to tensors, these operate elementwise.

On a number each function of this module is also a method, with the number as the first argument: `5.abs()` is `abs(5)`,
and `x.max(y)` is `max(x, y)`.

These rules hold for the functions of this module and of the [`tensor` module](#tensor-module):

- An argument of a dtype that the function does not support, such as an integer for a parameter `T: Float`, MUST be
  refused at check time with [`E2005`](./errors.md#e2005-invalid-dtype-for-operation): `sqrt(2)`, whose literal is an
  `i64`, and `pow(n, m)` with two `i64`. An integer literal beside a floating-point argument for the same type
  parameter, as in `pow(x, 2)` with an `f64` `x`, is [`E2001`](./errors.md#e2001-type-mismatch) ([Type of a
  literal](./types.md#type-of-a-literal)).
- Two arguments of two dtypes for two parameters of one type `T`, as in `max(a, b)`, `dot`, `matmul` and `conv2d`,
  MUST be refused at check time with [`E2004`](./errors.md#e2004-dtype-mismatch-in-binary-operation). A dtype that the
  function does not support comes first: `pow(n, x)` and `pow(n, 2.0)` with an `i64` `n` and an `f64` `x` are `E2005`.
- Where a function gives NaN, the bits are those of the [canonical NaN](./types.md#canonical-nan) wherever they can be
  seen.

### Basic arithmetic

- **`abs<T: Numeric>(x: T) -> T`**
  - Absolute value: `|x|`; for an integer it wraps at the width of the type, so `abs` of the
    smallest value is that value
  - Differentiable for floating-point: ∂abs/∂x = sign(x) (the value at x = 0 is 0)
  - Supported dtypes: i32, i64, f32, f64

- **`neg<T: Numeric>(x: T) -> T`**
  - Negation: `-x`
  - Differentiable: ∂neg/∂x = -1
  - Supported dtypes: i32, i64, f32, f64

- **`min<T: Ord>(a: T, b: T) -> T`**
  - Minimum of two values in the total order of the numbers, where -0.0 is below 0.0 and NaN comes last.
    `min(NaN, 1.0)` is 1.0, in both orders of the arguments
  - For tensors: elementwise minimum, with no broadcasting; two shapes MUST be refused at check time with
    [`E3015`](./errors.md#e3015-plain-operator-on-two-shapes) ([Elementwise binary](./shapes.md#elementwise-binary))
  - The second argument decides which `min` a call means: with a list of axes, as in `min(t, [0])`, it is the
    [reduction](#reductions). An array literal in this place is always the list of axes; for a tensor that is written
    there the call needs `tensor([..])`
  - Not differentiable (discontinuous gradient at a=b)

- **`max<T: Ord>(a: T, b: T) -> T`**
  - Maximum of two values in the order of `min`: `max(NaN, 1.0)` is the [canonical NaN](./types.md#canonical-nan), in
    both orders of the arguments
  - For tensors: elementwise maximum, with no broadcasting; two shapes MUST be refused as for `min`
  - The second argument decides as for `min`: `max(t, [0])` is the [reduction](#reductions)
  - Not differentiable (discontinuous gradient at a=b)

### Exponential and logarithmic

- **`exp<T: Float>(x: T) -> T`**
  - Exponential function: eˣ (e to the power `x`)
  - Differentiable: ∂exp/∂x = exp(x)
  - Supported dtypes: f32, f64
  - Semantics: matches exp() from ir.md#activation-and-elementwise-unary-operations

- **`log<T: Float>(x: T) -> T`**
  - Natural logarithm: `ln(x)`; it follows IEEE 754: the logarithm of 0 is negative infinity, and the logarithm of a
    negative number is the [canonical NaN](./types.md#canonical-nan)
  - Differentiable: ∂log/∂x = 1/x
  - Supported dtypes: f32, f64
  - Semantics: matches log() from ir.md#activation-and-elementwise-unary-operations

- **`log2<T: Float>(x: T) -> T`**
  - Base-2 logarithm: log₂(x)
  - Differentiable: ∂log2/∂x = 1/(x ln(2))
  - IEEE 754, as `log`: the logarithm of 0 is negative infinity, and of a negative number the canonical NaN

- **`log10<T: Float>(x: T) -> T`**
  - Base-10 logarithm: log₁₀(x)
  - Differentiable: ∂log10/∂x = 1/(x ln(10))
  - IEEE 754, as `log`: the logarithm of 0 is negative infinity, and of a negative number the canonical NaN

- **`sqrt<T: Float>(x: T) -> T`**
  - Square root: √x
  - Differentiable: ∂sqrt/∂x = 1/(2√x)
  - Supported dtypes: f32, f64
  - IEEE 754: the square root of a number below 0 is NaN, as section 2 of [`determinism.md`](../../determinism.md) says

- **`pow<T: Float>(base: T, exponent: T) -> T`**
  - Power function: `base` to the power `exponent`
  - Differentiable: ∂pow/∂base = exponent · pow(base, exponent - 1); a gradient with respect to `exponent` MUST be
    refused at check time with [`E5001`](./errors.md#e5001-unsupported-operation)
  - Special cases: `pow(0, 0) = 1`, `pow(x, 0) = 1`

### Trigonometric

- **`sin<T: Float>(x: T) -> T`**
  - Sine function (radians)
  - Differentiable: ∂sin/∂x = cos(x)
  - Supported dtypes: f32, f64

- **`cos<T: Float>(x: T) -> T`**
  - Cosine function (radians)
  - Differentiable: ∂cos/∂x = -sin(x)
  - Supported dtypes: f32, f64

- **`tan<T: Float>(x: T) -> T`**
  - Tangent function (radians)
  - Differentiable: ∂tan/∂x = sec²(x) = 1/cos²(x)
  - Supported dtypes: f32, f64

- **`asin<T: Float>(x: T) -> T`**
  - Arcsine (radians)
  - Differentiable: ∂asin/∂x = 1/√(1-x²)
  - IEEE 754: for x less than -1 or greater than 1 the result is NaN

- **`acos<T: Float>(x: T) -> T`**
  - Arccosine (radians)
  - Differentiable: ∂acos/∂x = -1/√(1-x²)
  - IEEE 754: for x less than -1 or greater than 1 the result is NaN

- **`atan<T: Float>(x: T) -> T`**
  - Arctangent (radians)
  - Differentiable: ∂atan/∂x = 1/(1+x²)
  - Supported dtypes: f32, f64

- **`atan2<T: Float>(y: T, x: T) -> T`**
  - Two-argument arctangent: `atan2(y, x) = atan(y/x)` with correct quadrant
  - Range: [-π, π]
  - Differentiable: ∂atan2/∂y = x/(x²+y²), ∂atan2/∂x = -y/(x²+y²)

### Hyperbolic

- **`sinh<T: Float>(x: T) -> T`**
  - Hyperbolic sine: `(exp(x) - exp(-x)) / 2`
  - Differentiable: ∂sinh/∂x = cosh(x)

- **`cosh<T: Float>(x: T) -> T`**
  - Hyperbolic cosine: `(exp(x) + exp(-x)) / 2`
  - Differentiable: ∂cosh/∂x = sinh(x)

- **`tanh<T: Float>(x: T) -> T`**
  - Hyperbolic tangent: `sinh(x) / cosh(x)`
  - Differentiable: ∂tanh/∂x = 1 - tanh²(x)
  - Common activation function in neural networks

### Rounding

- **`floor<T: Float>(x: T) -> T`**
  - Floor function: largest integer ≤ x
  - Not differentiable (discontinuous)

- **`ceil<T: Float>(x: T) -> T`**
  - Ceiling function: smallest integer ≥ x
  - Not differentiable (discontinuous)

- **`round<T: Float>(x: T) -> T`**
  - Round to nearest integer (ties round to even)
  - Not differentiable (discontinuous)

## `tensor` module

Tensor construction, manipulation, and linear algebra operations.

The signatures of this module use a short notation: `Tensor<T>` is a tensor of the dtype `T` with a shape that the
signature does not name, and `[i64]` is a list of dimensions. A tensor type in a source writes both arguments, the
dtype and the shape: `Tensor<f32, [2, 3]>` ([The tensor type](./shapes.md#the-tensor-type)). A call gives each argument
by its position and with no name; a parameter with a default after `=` may be left out together with all that follow it.
The names `Valid` and `Same` at the padding argument of `conv2d`, and the names of the dtypes at a dtype argument, are
read before any binding of the same name. A call has no prefix: `tensor.zeros([2])`, where no binding has the name
`tensor`, MUST be refused at check time with [`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner).

### Construction

The dtype is an argument at its position, as in `zeros([2], i64)`. When it is left out, the written type of the place
gives it: `let t: Tensor<i64, [2]> = zeros([2]);` makes `i64` elements. A parameter of a method whose type is a type
argument of the value in front of the `.`, such as the `T` of an `Option<T>` or a `Vec<T>`, is such a place
([Places](./shapes.md#dimensions-known-only-at-run-time)): with an `o` of the type `Option<Tensor<i64, [2]>>`,
`o.unwrap_or(zeros([2]))` makes `i64` elements. In a place with no written type the default `f32` holds, also as an
operand and as an argument for a type parameter: with a `t` of the type `Tensor<i64, [2]>`, `t + zeros([2])` MUST be
refused at check time with [`E2004`](./errors.md#e2004-dtype-mismatch-in-binary-operation), and `t + zeros([2], i64)`
is valid. A dtype argument that is not the dtype of the written type, as in
`let t: Tensor<i64, [2]> = zeros([2], f32);`, MUST be refused at check time with
[`E2001`](./errors.md#e2001-type-mismatch).

- **`zeros(shape: [i64], dtype: DType = f32) -> Tensor<dtype>`**
  - Creates tensor filled with zeros
  - Shape dimensions MUST NOT be negative; a dimension of size 0 is valid ([Index bounds](./ir.md#index-bounds))
  - Example: `zeros([2, 3])` produces rank-2 tensor with shape [2, 3]

- **`ones(shape: [i64], dtype: DType = f32) -> Tensor<dtype>`**
  - Creates tensor filled with ones
  - Shape dimensions MUST NOT be negative; a dimension of size 0 is valid ([Index bounds](./ir.md#index-bounds))

- **`full(shape: [i64], value: T, dtype: DType = infer) -> Tensor<dtype>`**
  - Creates tensor filled with constant `value`
  - When the dtype is left out, the written type of the place gives it, as for `zeros`; with no such type it is the
    type of `value`: `full([2], 3)` has `i64` elements
  - `value` stands where the dtype of the argument or of the place is expected ([Type of a
    literal](./types.md#type-of-a-literal)): `full([2], 3, i32)` has `i32` elements, and `full([2], 1, f32)` MUST be
    refused at check time with [`E2001`](./errors.md#e2001-type-mismatch)

- **`eye(n: i64, dtype: DType = f32) -> Tensor<dtype>`**
  - Creates n×n identity matrix
  - Output shape: [n, n]
  - Example: `eye(3)` produces [[1, 0, 0], [0, 1, 0], [0, 0, 1]]

- **`arange(start: T, end: T, step: T = 1) -> Tensor<T>`**
  - Creates 1D tensor with evenly spaced values in range [start, end)
  - Output shape: [ceil((end - start) / step)]
  - Example: `arange(0, 5, 2)` produces [0, 2, 4]

- **`linspace(start: T, end: T, num: i64) -> Tensor<T>`**
  - Creates 1D tensor with `num` evenly spaced values in range [start, end]
  - Output shape: [num]
  - Includes both endpoints

### Shape operations

These functions map directly to IR operations from ir.md#shape-manipulation:

- **`reshape(input: Tensor<T>, new_shape: [i64]) -> Tensor<T>`**
  - Semantics: ir.md#shape-manipulation Reshape
  - Element count MUST be preserved
  - Exactly one entry MAY be the marker `-1`, which is not a dimension ([Reshape](./ir.md#shape-manipulation)). In a
    source the marker is the literal `-1` in the list of the call, with or without parentheses around it; another entry
    with the value -1, such as a parameter or the name of a `const`, is a negative dimension
    ([`E3006`](./errors.md#e3006-negative-dimension))

- **`transpose(input: Tensor<T>, axes: [i64] = infer) -> Tensor<T>`**
  - Semantics: ir.md#shape-manipulation Transpose
  - Default (no axes): reverses all axes
  - With axes: permutes according to specified order

- **`expand_dims(input: Tensor<T>, axes: [i64]) -> Tensor<T>`**
  - Semantics: ir.md#shape-manipulation ExpandDims
  - Inserts singleton dimensions at specified positions

- **`squeeze(input: Tensor<T>, axes: [i64] = all) -> Tensor<T>`**
  - Semantics: ir.md#shape-manipulation Squeeze
  - Default: removes all dimensions that are the number 1 at check time
    ([Dimensions known only at run time](./shapes.md#dimensions-known-only-at-run-time))
  - With axes: removes only specified dimensions (MUST have size 1)

- **`flatten(input: Tensor<T>) -> Tensor<T>`**
  - Convenience: `reshape(input, [-1])`
  - Flattens to 1D tensor

### Indexing and slicing

- **`index(input: Tensor<T>, indices: [i64]) -> T`**
  - Semantics: ir.md#indexing-and-slicing Index
  - Extracts single element (returns rank-0 scalar)

- **`slice(input: Tensor<T>, starts: [i64], ends: [i64], steps: [i64] = all_ones) -> Tensor<T>`**
  - Semantics: ir.md#indexing-and-slicing Slice
  - Default steps: [1, 1, ...]

- **`gather(input: Tensor<T>, indices: Tensor<i32|i64>) -> Tensor<T>`**
  - Semantics: ir.md#indexing-and-slicing Gather

- **`concat(tensors: [Tensor<T>], axis: i64) -> Tensor<T>`**
  - Concatenates tensors along specified axis
  - All tensors MUST have same shape except along concat axis
  - Output shape: sum of extents at concat axis, other dims unchanged

- **`stack(tensors: [Tensor<T>], axis: i64 = 0) -> Tensor<T>`**
  - Stacks tensors along new axis
  - All tensors MUST have identical shapes
  - Output rank: input_rank + 1

### Reductions

- **`sum(input: Tensor<T>, axes: [i64] = all, keepdims: bool = false) -> Tensor<T>`**
  - Semantics: ir.md#reductions Sum, in the [order of a sum](./ir.md#order-of-a-sum); gives 0 over an
    [empty axis](./ir.md#empty-axes)
  - Default: sum over all axes (produces scalar)
  - With axes: sum over specified axes

- **`mean(input: Tensor<T>, axes: [i64] = all, keepdims: bool = false) -> Tensor<T>`**
  - Semantics: ir.md#reductions Mean, in the [order of a sum](./ir.md#order-of-a-sum)
  - Divides by product of reduced dimension extents; no value over an [empty axis](./ir.md#empty-axes)

- **`max(input: Tensor<T>, axes: [i64] = all, keepdims: bool = false) -> Tensor<T>`**
  - Maximum over specified axes, in the order of [`max`](#basic-arithmetic) on two values; no value over an
    [empty axis](./ir.md#empty-axes)
  - Not differentiable (use softmax for differentiable approximation)

- **`min(input: Tensor<T>, axes: [i64] = all, keepdims: bool = false) -> Tensor<T>`**
  - Minimum over specified axes, in the order of [`min`](#basic-arithmetic) on two values; no value over an
    [empty axis](./ir.md#empty-axes)
  - Not differentiable

- **`prod(input: Tensor<T>, axes: [i64] = all, keepdims: bool = false) -> Tensor<T>`**
  - Product of elements over specified axes, in the [order of a sum](./ir.md#order-of-a-sum); gives 1 over an
    [empty axis](./ir.md#empty-axes)
  - Differentiable: the gradient uses the product of the other elements and no quotient, so it is right when an element
    is 0 ([Reductions](./autodiff.md#reductions))

### Linear algebra

- **`dot(lhs: Tensor<T>, rhs: Tensor<T>) -> Tensor<T>`**
  - Semantics: ir.md#linear-and-tensor-algebra Dot, with a rank-1 operand in the [order of a sum](./ir.md#order-of-a-sum)
  - Supports all rank combinations from ir.md

- **`matmul(lhs: Tensor<T>, rhs: Tensor<T>) -> Tensor<T>`**
  - Semantics: ir.md#linear-and-tensor-algebra MatMul; each element adds its products from left to right, which is not
    the order of `dot` with a rank-1 operand
  - Batched matrix multiplication with broadcasting
  - Both inputs MUST have rank ≥ 2

- **`conv2d(input: Tensor<T>, filter: Tensor<T>, strides: [i64] = [1, 1], padding: Padding = Valid) -> Tensor<T>`**
  - Semantics: ir.md#linear-and-tensor-algebra Conv2d; the filter is not flipped, and each element adds its products as
    `matmul` does
  - Input format: NHWC
  - Filter format: HWCF
  - Strides: constant expressions, as the step of a slice is ([Indexing a tensor](./shapes.md#indexing-a-tensor))
  - Padding: one of the bare names `Valid` and `Same`; an odd pad of `Same` goes to the end (bottom, right). `Custom` is
    a padding of an IR text only

### Activation functions

- **`relu(input: Tensor<T>) -> Tensor<T>`**
  - Semantics: ir.md#activation-and-elementwise-unary-operations Relu
  - Rectified linear unit: `x` where `x` is greater than 0, else 0, so a NaN gives 0
  - Differentiable: gradient is 1 for x>0, 0 otherwise

- **`sigmoid(input: Tensor<T>) -> Tensor<T>`**
  - Sigmoid function: σ(x) = 1 / (1 + exp(-x))
  - Differentiable: ∂σ/∂x = σ(x)(1 - σ(x))
  - Output range: (0, 1)

- **`softmax(input: Tensor<T>, axis: i64 = -1) -> Tensor<T>`**
  - Softmax function: softmax(x)ᵢ = exp(xᵢ) / Σⱼ exp(xⱼ), where Σ has the [order of a sum](./ir.md#order-of-a-sum)
  - Normalizes to probability distribution (sums to 1 along axis)
  - Differentiable: Jacobian computed via ∂softmax/∂x = diag(softmax) - softmax ⊗ softmax

## `diff` module

Automatic differentiation entry points. These entry points take a function as a value; a function value and the
function type `fn(T) -> U` are not in Core v1, so the entry points below are not Core v1 forms. Core v1 writes a
gradient with the attribute `#[grad(g, p1, ..., pk)]` before a function, which declares the gradient function `g`
([Source form](./autodiff.md#source-form-the-gradient-attribute)); the type `diff T` is not in Core v1 either.

In these signatures `T'` and `U'` are the gradient types (tangent or cotangent) of `T` and `U`; a value of `T'` has
the dtype and shape of the value of `T` that it belongs to, and likewise for `U'`.

- **`grad<T, U>(f: fn(T) -> U, x: T) -> T'`**
  - Computes gradient of scalar-valued function f at point x
  - U MUST be scalar (rank-0 tensor or f32/f64)
  - Returns gradient with same shape as x
  - Semantics: reverse-mode autodiff from autodiff.md

- **`jacobian<T, U>(f: fn(T) -> U, x: T) -> Tensor`**
  - Computes Jacobian matrix of f at x
  - If f: ℝⁿ → ℝᵐ, Jacobian has shape [m, n]
  - Each row i contains gradient of fᵢ with respect to x

- **`vjp<T, U>(f: fn(T) -> U, x: T) -> (U, fn(U') -> T')`**
  - Vector-Jacobian product (reverse-mode AD)
  - Returns: (forward output, backward function)
  - Backward function maps cotangent of output to cotangent of input

- **`jvp<T, U>(f: fn(T) -> U, x: T, v: T') -> (U, U')`**
  - Jacobian-vector product (forward-mode AD)
  - Returns: (forward output, directional derivative along v)

- **`value_and_grad<T, U>(f: fn(T) -> U, x: T) -> (U, T')`**
  - Convenience: returns both function value and gradient
  - More efficient than calling f and grad separately

## `io` module

Minimal console I/O for debugging.

- **`print<T: Display>(value: T) -> unit`**
  - Writes value to stdout without trailing newline
  - The table below gives the bytes

- **`println<T: Display>(value: T) -> unit`**
  - Writes value to stdout with trailing newline

- **`eprint<T: Display>(value: T) -> unit`**
  - Writes value to stderr without trailing newline

- **`eprintln<T: Display>(value: T) -> unit`**
  - Writes value to stderr with trailing newline

- **`debug<T: Debug>(value: T) -> unit`**
  - Writes debug representation to stdout without trailing newline
  - Writes the bytes that `print` writes, but a `String` in double quotes and with the escapes of a string literal
    ([String escapes](./language.md#string-escapes)): `debug("a")` writes `"a"`
  - Shows internal structure (tensors show shape, dtype, and values)

The four print functions write these bytes. The trailing newline of `println` and `eprintln` is one LF (`0x0A`).

| Value | Bytes |
| --- | --- |
| an integer | the decimal digits with no leading zero, after a `-` when the value is below 0: `-5` |
| a `bool` | `true` or `false` |
| a `String` | the bytes of the string, with no quotes |
| a finite `f32` or `f64` | the decimal text that is described below: `1.5`, `-0.0` |
| an infinity | `inf` or `-inf` |
| a NaN | `NaN`, for every NaN |

The text of a finite floating-point value has no exponent and at least one digit on each side of the `.`: `1000.0`,
`0.0000001`. It has the fewest significant digits that read back to the same bits; of two such texts it is the one
nearer to the value, and of two that are as near the one whose last digit is even. `debug` writes a LF, CR, TAB, NUL,
`\` or `"` of a `String` as `\n`, `\r`, `\t`, `\0`, `\\` or `\"`, every other
[forbidden code point](./lexical.md#source-text) as `\u{HEX}` with upper-case digits and no leading zero, and every
other character as it is.

## Pure-MIND standard surface (RFC 0005, normative)

> **Status:** stable (mind-spec v1.0, ratified by mindc 0.4.2).
>
> The pure-MIND standard surface is an **additive** module layer that lives next to
> the high-level modules above. The high-level modules (`core`, `math`, `tensor`,
> `diff`, `io`) describe *what* a conforming implementation MUST provide. The
> pure-MIND surface defines *how* the four most common dynamic collections and
> POSIX-shaped I/O are themselves written **in MIND**, on top of a fixed set of
> seven host-supplied intrinsics, so that a conforming implementation MAY ship
> them as `.mind` source instead of as compiler-internal builtins.

### The seven `__mind_*` intrinsics

These are the **only** host-supplied primitives the pure-MIND modules rely on.
Implementations MUST expose them with the signatures below. All addresses are
opaque `i64` handles — there is no built-in pointer type, and MIND code MUST NOT
make assumptions about address representation beyond opacity:

The reference implementation (mindc v0.10.9, `runtime-support/mind_intrinsics.c` and
`runtime-support/mind_alloc_guard.h`) exposes these seven core primitives with the **exact** signatures below.
Address arithmetic is performed by the **caller** in MIND source (e.g.
`__mind_load_i64(addr + i * 8)`) — load/store take a single absolute address,
not an `(addr, offset)` pair:

| Intrinsic | Signature | Purpose |
| --- | --- | --- |
| `__mind_alloc` | `(bytes: i64) -> i64` | Allocate `bytes` bytes, return opaque base address (`0` on failure). |
| `__mind_realloc` | `(addr: i64, new_bytes: i64) -> i64` | Resize the region at `addr`; the old bytes stay, up to the smaller of the two sizes; returned address MAY differ. `realloc(0, n)` ≡ `alloc(n)`. |
| `__mind_free` | `(addr: i64) -> i64` | Release the region at `addr`; returns `0` on success. `free(0)` is a no-op. |
| `__mind_load_i64` | `(addr: i64) -> i64` | Load an aligned 8-byte value at the absolute address `addr`. |
| `__mind_store_i64` | `(addr: i64, value: i64) -> i64` | Store `value` as 8 bytes at the absolute address `addr`; returns `0`. |
| `__mind_read` | `(fd: i64, buf: i64, count: i64, offset: i64) -> i64` | POSIX `pread`-shaped; returns bytes read or `-errno`. |
| `__mind_write` | `(fd: i64, buf: i64, count: i64, offset: i64) -> i64` | POSIX `pwrite`-shaped; returns bytes written or `-errno`. An `offset` of 0 or more on a stream with no position, such as a pipe, writes nothing and gives a value below 0. |

> **Additive byte-precise + width intrinsics (shipped, RFC 0005 Phase 1.6).**
> The reference implementation also ships single-address width-precise
> load/store siblings — `__mind_load_i8` / `__mind_store_i8` (the byte-precise
> store the `std.string`/`std.sha256`/`std.toml` migration anchors on), plus
> `__mind_load_i16` / `__mind_store_i16` / `__mind_load_i32` / `__mind_store_i32`
> — each with the same single-absolute-address shape as the `i64` pair. These
> are additive to the seven-primitive minimum; a conforming implementation MAY
> expose a narrower set, but the pure-MIND `std` modules as shipped in v0.10.9
> use `__mind_load_i8` (e.g. `std/map.mind`'s string-key byte comparison).

### Address validity and raw memory functions

The address rules of these intrinsics, the list of the raw memory functions and the checks of the index
functions of the standard library are in [Memory model](./memory.md#raw-memory).

### Four pure-MIND modules

The compiler MUST ship `std/vec.mind`, `std/string.mind`, `std/map.mind`, and
`std/io.mind` as part of its own distribution (bundled into the binary, or
discoverable on the canonical module path) and resolve `import std.<name>;`
to them automatically when the `std-surface` feature is enabled. As of
the reference implementation's v0.7.1 release `std-surface` is on by default,
so this resolution is the default behaviour of a shipped `mindc`; building with
`--no-default-features` opts back out to the low-level-only subset.

- **`std.vec`** — The growable sequence `Vec<i64>` over `i64`-shaped slots. Eight-byte stride. An empty
  `Vec` has the capacity 0, the first push onto it gives the capacity 4, and a push that finds every slot in use doubles
  the capacity. An array literal of `n` elements makes a `Vec` of the capacity that `n` pushes give: 0 for no element, 4
  for 1 to 4, 8 for 5 to 8, and so on. A value of the type `Vec<i64>` is a
  [container record](./memory.md#records-and-containers) with three `i64` fields `addr`, `len` and `cap` (Option-C
  struct ABI).

  > **Planned (not yet shipped).** A tail-removing `vec_pop` is on the roadmap
  > but is **not** present in the reference implementation as of v0.10.9.

- **`std.string`** — UTF-8 `String` shaped as `Vec<u8>`. The type is named `String`; like every entity of the standard
  library it is available without an import, and a string literal has this type
  ([Type formation](./types.md#type-formation)). The container stores raw bytes; UTF-8 well-formedness is a documented
  invariant the producer MUST uphold. Signatures:
  `string_push_byte(s: String, b: i64) -> String` (appends the low 8 bits of `b` as one byte to the record of `s` in
  place and returns `s`), `string_slice_from(s: String, start: i64) -> String` (a new record with a copy of the bytes
  from `start`; a `start` below 0 is taken as 0, and a `start` that is not below the length gives an empty string). A
  string from `string_new`, from a literal or from a slice function has the capacity 0. A push whose bytes do not fit
  sets a capacity of 0 to 16 and then doubles the capacity until they fit. Note `string_validate_utf8` is an
  **explicit** opt-in check — there is no implicit in-band validation on push.

  > **Native backend (informative).** In the native backend since v0.10.4, the handle
  > `{addr, len, cap = 0}` of a string literal is written at compile time into the
  > read-only literal segment, so a store through it faults. See
  > [MLIR Lowering](./mlir-lowering.md#native-backend-refusals-informative).

  > **Planned (not yet shipped).** A by-index `string_set` and an explicit
  > `string_free` are on the roadmap but are **not** present in the reference
  > implementation as of v0.10.9.

- **`std.map`** — Insertion-ordered map on parallel `i64`/`i64` arrays.
  The map type is `Map<i64, i64>`, a four-field heap record: `keys_addr`, `vals_addr`,
  `len`, `cap`. Iteration order MUST be insertion order — this is normative
  for determinism.

  A `Map<i64, i64>` value is a [container record](./memory.md#records-and-containers). Its capacity
  grows as the capacity of a `Vec` does. Signature:
  `map_insert(m: Map<i64, i64>, key: i64, value: i64) -> Map<i64, i64>` (changes the record of `m` in place and
  returns `m`). A map holds one pair for one key: when `m` holds no pair with the key, `map_insert` adds the pair at the
  end; when it holds one, that pair gets the new value and keeps its place in the order, and `map_len` stays the same.

  > **Planned (not yet shipped).** Key removal and an explicit free function —
  > e.g. `map_remove`, `map_free` — are on the RFC 0005 roadmap but are **not**
  > present in the reference implementation as of v0.10.9. The bucket-hash index (today the
  > lookup is a deterministic linear scan over insertion order) lands once
  > `loop` codegen matures. A conforming implementation MAY ship these, but
  > MUST NOT present them as part of the current shipped surface.

- **`std.io`** — Standard-stream handles + byte I/O on the POSIX-shaped
  intrinsics. The `File` struct is a one-field record `{ fd: i64 }`. All
  errors surface as a negative return value (negated `errno`); modules MUST
  NOT silently swallow them.
  Path-level file operations (open/close/stat/read-to-string/directory walk)
  live in the separate **`std.fs`** module, not `std.io`.

### Functions of the four pure-MIND modules

The table gives each public function of the four modules. A function that changes a container and returns a container
returns the handle that it received, and an index `i` outside the container makes the defined stop
([Library functions that check](./memory.md#library-functions-that-check)). A function that takes or gives an address is
a [raw memory function](./memory.md#raw-memory-functions). A method of a `Vec` in the table takes a `Vec<T>` and
values of its element type `T`; `v.get(-1)` and `v.set(-1, 1)` are refused as `v[-1]` is
([Records and containers](./memory.md#records-and-containers)). `map_new`, `map_len`, `map_cap`,
`map_value_at` and `map_insert` serve a `Map<String, i64>` with `String` keys too, as in
`let m: Map<String, i64> = map_new();`, with the equality of keys of `map_get_str`. An entry "as above" stands in
[Four pure-MIND modules](#four-pure-mind-modules).

| Function | Result | Value |
| --- | --- | --- |
| **`std.vec`** | | |
| `vec_new()` | `Vec<i64>` | a new empty vector |
| `vec_len(v: Vec<i64>)` | `i64` | the number of elements; also the method `v.len()` |
| `vec_cap(v: Vec<i64>)` | `i64` | the capacity in elements |
| `vec_addr(v: Vec<i64>)` | `i64` | the address of the element 0; 0 when the capacity is 0 |
| `vec_get(v: Vec<i64>, i: i64)` | `i64` | the element `i`; also `v[i]` and the method `v.get(i)`, with the same stop ([Index bounds](./ir.md#index-bounds)) |
| `vec_set(v: Vec<i64>, i: i64, value: i64)` | `i64` | 0; replaces the element `i` with `value`; also the method `v.set(i, value)`, whose `i` is an index as in `v[i]` |
| `vec_push(v: Vec<i64>, value: i64)` | `Vec<i64>` | `v`; appends `value` to the record of `v` in place; also the method `v.push(value)` |
| `vec_zeroed(n: i64)` | `i64` | the address of `n` new slots of 8 bytes that hold 0; 0 when `n` is 0 or below |
| `vec_free(v: Vec<i64>)` | `i64` | 0; releases the storage of `v` |
| **`std.string`** | | |
| `string_new()` | `String` | a new empty string |
| `string_len(s: String)` | `i64` | the number of bytes; also the method `s.len()` |
| `string_cap(s: String)` | `i64` | the capacity in bytes |
| `string_addr(s: String)` | `i64` | the address of the byte 0; 0 for a string from `string_new` |
| `string_get_byte(s: String, i: i64)` | `i64` | the byte `i`, from 0 to 255 |
| `string_push_byte(s: String, b: i64)` | `String` | as above |
| `string_push_str(dst: String, src: String)` | `String` | `dst`; appends the bytes of `src` to the record of `dst` in place |
| `string_push_i64(s: String, n: i64)` | `String` | `s`; appends the text that `print(n)` writes to the record of `s` in place |
| `string_push_capacity(len: i64, cap: i64)` | `i64` | the capacity of a string of `len` bytes and the capacity `cap` after a push of one byte; 0 when `len` or `cap` is negative, when `cap` is not 0 and below `len`, and when `len + 1` is outside `i64` |
| `string_eq(a: String, b: String)` | `i64` | 1 when `a` and `b` hold the same bytes, else 0 |
| `string_starts_with(haystack: String, needle: String)` | `i64` | 1 when the first bytes of `haystack` are the bytes of `needle`, else 0; 1 for an empty `needle` |
| `string_contains(haystack: String, needle: String)` | `i64` | 1 when the bytes of `needle` stand in `haystack` one after the other, else 0; 1 for an empty `needle` |
| `string_slice(s: String, start: i64, end: i64)` | `String` | as `string_slice_from`, with the bytes before `end` only; an `end` above the length is taken as the length, and an `end` that is not above `start` gives an empty string |
| `string_slice_from(s: String, start: i64)` | `String` | as above |
| `string_validate_utf8(s: String)` | `i64` | 0 when the bytes are well-formed UTF-8, else a value below 0 |
| **`std.map`** | | |
| `map_new()` | `Map<i64, i64>` | a new empty map |
| `map_len(m: Map<i64, i64>)` | `i64` | the number of pairs; also the method `m.len()` |
| `map_cap(m: Map<i64, i64>)` | `i64` | the capacity in pairs |
| `map_keys_addr(m: Map<i64, i64>)` | `i64` | the address of the first key; 0 when the capacity is 0 |
| `map_vals_addr(m: Map<i64, i64>)` | `i64` | the address of the first value; 0 when the capacity is 0 |
| `map_key_at(m: Map<i64, i64>, i: i64)` | `i64` | the key of the pair `i`, counted from 0 in insertion order |
| `map_value_at(m: Map<i64, i64>, i: i64)` | `i64` | the value of the pair `i` |
| `map_insert(m: Map<i64, i64>, key: i64, value: i64)` | `Map<i64, i64>` | as above |
| `map_get(m: Map<i64, i64>, key: i64)` | `i64` | the value of the pair with the key; 0 when `m` holds no pair with the key |
| `map_contains_key(m: Map<i64, i64>, key: i64)` | `i64` | 1 when `m` holds a pair with the key, else 0 |
| `map_get_str(m: Map<String, i64>, key: String)` | `i64` | as `map_get`; two keys are the same when they hold the same bytes |
| `map_contains_key_str(m: Map<String, i64>, key: String)` | `i64` | as `map_contains_key`, with the keys of `map_get_str` |
| **`std.io`** | | |
| `stdin()`, `stdout()`, `stderr()` | `File` | the handle of the stream, whose `fd` is 0, 1 and 2 |
| `file_fd(f: File)` | `i64` | the field `fd` |
| `file_read(f: File, buf_addr: i64, count: i64, offset: i64)` | `i64` | what `__mind_read(f.fd, buf_addr, count, offset)` gives; the `offset` -1 is the current position of the stream |
| `file_write(f: File, buf_addr: i64, count: i64, offset: i64)` | `i64` | what `__mind_write(f.fd, buf_addr, count, offset)` gives; the `offset` -1 is the current position of the stream |
| `print_bytes(buf_addr: i64, count: i64)` | `i64` | as `file_write` to `stdout()` at the current position |
| `eprint_bytes(buf_addr: i64, count: i64)` | `i64` | as `file_write` to `stderr()` at the current position |
| `read_stdin_bytes(buf_addr: i64, count: i64)` | `i64` | as `file_read` from `stdin()` at the current position |
| `io_isatty(f: File)` | `i64` | 1 when `f` is a terminal, else 0 |
| `sgr_reset()`, `sgr_bold()`, `sgr_dim()`, `sgr_italic()`, `sgr_underline()`, `sgr_blink()`, `sgr_reverse()`, `sgr_strikethrough()` | `i64` | the style codes 0, 1, 2, 3, 4, 5, 7 and 9, in this order |
| `sgr_fg_black()`, `sgr_fg_red()`, `sgr_fg_green()`, `sgr_fg_yellow()`, `sgr_fg_blue()`, `sgr_fg_magenta()`, `sgr_fg_cyan()`, `sgr_fg_white()`, `sgr_fg_default()` | `i64` | the text colour codes 30 to 37 and 39, in this order |
| `sgr_bg_black()`, `sgr_bg_red()`, `sgr_bg_green()`, `sgr_bg_yellow()`, `sgr_bg_blue()`, `sgr_bg_magenta()`, `sgr_bg_cyan()`, `sgr_bg_white()`, `sgr_bg_default()` | `i64` | the background colour codes 40 to 47 and 49, in this order |
| `string_push_ansi_sgr(s: String, code: i64)` | `String` | `s`; appends the bytes `0x1B` and `0x5B`, the text that `print(code)` writes, and the byte `0x6D` to the record of `s` in place |

### `import std.<name>` resolution

When the `cross-module-imports` feature is enabled, an `import std.<name>;`
declaration MUST resolve through the project module table. The resolver
rules:

1. **Bundled stdlib is registered first.** The compiler prepends the four
   pure-MIND modules to the user's parsed module list before constructing
   the module table.
2. **No shadowing.** `std` at the head of an import always names the standard library. A project file with such a path
   is the module `crate.std.<name>` ([Project layout](./package.md#project-layout)).
3. **Per-arg signature matching (Phase B).** When an imported function
   is invoked, the compiler matches arguments against the declared parameter
   types of the imported `fn` by the rules of
   [Type of a literal](./types.md#type-of-a-literal) and
   [Implicit change of a number type](./types.md#implicit-change-of-a-number-type).
4. **Fall-through to loose typing.** If the imported declaration uses an
   export-block without parameter types (Phase A donor form), the call
   defaults to `ScalarI64` and MUST still resolve.

### Environment override

Implementations MAY honour the `MIND_STDLIB_PATH` environment variable
as an override for the bundled pure-MIND modules. When set, the
variable MUST point at a directory containing all four `.mind` files
(`vec.mind`, `string.mind`, `map.mind`, `io.mind`). If every file
parses, the project loader uses them in place of the bundled blobs;
otherwise the loader falls back to the bundled set.

The override is informative — implementations that do not provide the
pure-MIND surface at all (e.g. minimal embedded profiles) need not
implement it. The reference implementation honours it from mindc 0.4.3
onwards (RFC 0005 Phase D₁) behind the `cross-module-imports` feature.

Use case: a regulated deployment that needs a stricter `std.string`
(inline UTF-8 validation, length bound, etc.) can ship a forked
stdlib without rebuilding `mindc`.

### Diagnostic fidelity for imported `pub fn`s (informative)

When a call to an imported `pub fn` mismatches the declared signature
on a parameter whose type annotation is a Named struct, conforming
implementations SHOULD preserve the struct's name in the resulting
error message rather than collapsing it to the lowered ABI type. For
example, given `pub fn vec_set(v: Vec<i64>, i: i64, x: i64) -> i64`, a call
that passes a tensor where `Vec<i64>` was declared SHOULD produce a message
of the shape "expects Vec<i64> (heap-record i64 addr), got
Tensor<f32, [3]>". This is a diagnostic-only contract — the underlying
compatibility check stays permissive under the Option-C heap-record
ABI (i64 values still accept into Named struct params), which is a gap of
the reference ([`E2001`](./errors.md#e2001-type-mismatch)). The reference
implementation ships this behaviour from mindc 0.4.4 onwards (RFC 0005
Phase D₂a).

### Self-host smoke (informative — Phase 6 ladder)

A conforming implementation MAY ship a pure-MIND tokeniser built on
top of the seven `__mind_*` intrinsics + the four pure-MIND modules.
This is the first step of the Phase 6 self-host ladder. Phase 6
sub-steps:

- **6.1 (lexer):** a pure-MIND tokeniser that produces a `Vec<i64>`
  stride-3 token stream byte-identical to the reference implementation's
  internal tokeniser on a documented fixture corpus. Shipped in
  mindc v0.4.4 as `examples/lexer/`.
- **6.2a (parser):** Pratt parser on top of the lexer, producing AST
  nodes as heap-record structs with i64-addr recursive fields under
  Option-C ABI. 12 AST node kinds + 7 operator tags. Shipped in
  mindc v0.4.4 as `examples/parser/`.
- **6.2b (mindc grammar growth — optional ergonomic):**
  `while`-statement parsing + array literals + cdylib const-blob
  linkage. Lifts the O(N) source-line tax that recursion-only + per-
  entry `__mind_store_i64` impose. Tracked at
  `mind/docs/rfcs/0005-phase-6-2-mindc-gaps.md`.
- **6.3 (type-checker):** symbol table via `std.map`, type-check pass
  in pure MIND. Seven type tags frozen (`ty_unknown=0`, `ty_i64=1`,
  `ty_f64=2`, `ty_bool=3`, `ty_vec=4`, `ty_string=5`, `ty_unit=6`).
  Shipped in mindc v0.4.4 as `examples/typecheck/` (734 LOC `main.mind`
  + supporting files). Stubs documented for 6.3b: full call-site
  signature matching (needs parser to stash return-type slot on
  `ast_fn_def`), `let`-init mismatch diagnostics, cross-fn name
  hoisting, struct/enum type-name resolution, `Result`-shaped
  diagnostic node.
- **6.4 (MLIR emit):** emit `module { func.func @... }` strings via
  `std.string` + `__mind_write`. Shipped in mindc v0.4.4 as
  `examples/emit_ir/`.
- **6.5 (fixed-point bootstrap):** the pure-MIND compiler compiles
  itself to a `.so` whose output is byte-identical to the reference
  implementation's output on the same input. **= apex of the
  self-host thesis.**

Self-host is informative — not every conforming implementation has
to ship a MIND-written compiler. The contract is only that the
language is *expressive enough* to compile itself on top of the
documented intrinsics + stdlib surface. As of the reference
implementation's v0.10.x line the **bootstrap/front-end self-hosts**:
the pure-MIND front-end reproduces the reference output byte-for-byte
on the `mic@1` text, `mic@3` binary, and native-ELF gates.
Full-chain Rust-independence of the *whole* toolchain (driver, build
orchestration, remaining Rust compiler phases) is **roadmap**, not a
current property — implementations MUST NOT describe the toolchain as
"Rust-independent" on the strength of the front-end fixed point alone.

Loop primitive caveat: mindc v0.4.4 expresses loops as tail
recursion because `while` is not yet a statement-level construct.
Phase 6.2 either adds `while`-statement parsing or keeps recursion
as the canonical MIND loop primitive; either choice is conforming.

### Compile-speed guarantee

The pure-MIND modules and their resolver MUST remain selectable through
module-level feature flags (`std-surface`, `cross-module-imports`) so that an
implementation can still produce the pre-RFC-0005 frontend on demand. The
byte-identity invariant attaches to the **flags-off** build: with `std-surface`
disabled (the reference implementation's `--no-default-features` subset), the
frontend MUST be byte-identical to the pre-RFC-0005 pipeline.

As of the reference implementation's v0.7.1 release, `std-surface` is the
**shipped default** (`default = ["std-surface"]` in `Cargo.toml`), so the
high-level surface executes on every shipped binary. Promoting it to the
default does **not** weaken the determinism contract: cross-substrate Q16.16
byte-identity is preserved across the flip (the reference implementation's
keystone suite verifies 7/7 byte-identical lowering across substrates before
and after). Constructs that have **not** been promoted (by-value
tuple/aggregate returns, `region { }` interiors) remain behind a separate
`std-surface-experimental` gate and MUST fail loud — never silently
miscompile — under the default feature set.

A conforming implementation that exposes both features MUST publish a
benchmark gate asserting that the headline `parse_typecheck_ir` workloads do
not regress by more than 10% against a published baseline (normative change
of specification 1.7.0, decided by the specification owner on
2026-10-07). (The reference
implementation enforced +5%, then +7% from mindc 0.4.3; it now applies the
one-sided +10% threshold described in
[IR stability](./ir-stability.md), which is what its gate runs. This text
previously stated 7% while the gate enforced 10%. The bound is to be tightened
only when the gate's measured run-to-run noise is well below the tighter value;
otherwise the gate would fail on noise alone.)

## Cryptographic & protocol primitive modules (informative — implementation status)

> **Status:** shipped in the reference implementation's v0.10.x line as
> pure-MIND `std/` modules. These modules are **informative** for Core v1
> conformance — a conforming implementation is NOT required to provide them.
> This section exists so the spec states their scope precisely and so
> downstream documentation cannot overclaim it.

The reference implementation ships a set of pure-MIND cryptographic and
protocol primitives and one HTTPS client module. Each primitive is
deterministic and validated against the relevant RFC / NIST known-answer
test (KAT) vectors. `std.https` is not a primitive: it reads the world and
is tested against loopback and OpenSSL servers, not KAT vectors.

- **Symmetric / hashing:** AES-128-GCM (AEAD), ChaCha20-Poly1305 (AEAD,
  RFC 8439), SHA-256, SHA-512 / SHA-384, HKDF, Keccak / SHA-3 + SHAKE
  (FIPS 202).
- **Public-key:** X25519 (ECDH), RSA-PSS-SHA256 (verify),
  ECDSA-P256 / secp256r1 (verify), ML-KEM-768 (FIPS 203, post-quantum KEM),
  X25519MLKEM768 (hybrid key exchange). ECDSA P-384 (verify) is part of
  X.509 chain validation.
- **PKI:** X.509 / DER certificate parsing + signature verification, and
  server-chain path validation from the leaf through intermediates to a
  caller-supplied anchor set (`x509_verify_server_chain`, v0.10.3).
- **TLS 1.3:** key schedule (HKDF-Expand-Label / Derive-Secret), AEAD record
  layer, transcript hash + Finished MAC, and handshake-crypto orchestration
  verified by replaying the RFC 8448 trace vectors; a bounded sans-IO client
  built on them.
- **HTTPS:** `std.https` (v0.10.3), authenticated HTTPS GET and POST for
  executables built with `mindc build` on Linux. It runs the TLS 1.3 client,
  authenticates the chain against the system CA bundle, and speaks HTTP/1.1.
  A call is a world read (DNS, network, kernel entropy, clock): the
  determinism veto refuses it without `--allow-nondeterministic`.
- **HTTP/2:** HPACK header compression (RFC 7541) and the binary framing
  layer (RFC 9113).

**Honest scope — what this is and is not.** The modules are
**correctness-first** primitives and a bounded HTTPS client:

- The `std.https` server profile is TLS 1.3 with an RSA-2048 leaf key and an
  `rsa_pss_rsae_sha256` CertificateVerify. A leaf with another key type or
  size is refused with `https_err_unsupported_key`.
- **Revocation (CRL, OCSP) is not checked.** Redirects are not followed: a
  3xx is returned as the response.
- Chain validation has stated limits: DNS/IP-only name constraints, at most 8
  certificates in a chain, at most 1024 trust anchors (in at most 4 MiB),
  exact-DER issuer matching. A case outside the limits fails closed.
- **HPACK is decode-only**; a compliant encoder is roadmap.
- The primitive modules (all of the above except `std.https`) are validated
  for bit-exactness against KAT/RFC vectors and inherit the language's
  determinism guarantees. `std.https` reads the world and is not
  deterministic. No module is constant-time-audited, none carries a
  side-channel resistance claim, and no general performance claim is made
  for them.

Revocation checking, HPACK encoding, additional cipher/signature suites
(AES-256-GCM, Ed25519, ML-DSA), and HTTP/3 + QUIC are not provided in `std`.
Documentation that describes this surface MUST state the limits above (leaf
key profile, no revocation check) when it uses the words "HTTPS support"; the
accurate description of the other modules is *RFC/NIST-KAT-verified
cryptographic and protocol primitives written in pure MIND*.

## Implementation requirements

Conforming implementations MUST:

1. **Provide all functions listed**: No omissions permitted for Core v1 conformance
2. **Match semantics**: Behavior MUST align with referenced IR operations and autodiff rules
3. **Report errors consistently**: Use error codes from errors.md where applicable
4. **Preserve determinism**: Same inputs MUST produce same outputs for a program that keeps the address rules of
   [Address validity](./memory.md#address-validity). Scalar IEEE-754 arithmetic (+ − × ÷ √) and integer/Q16.16
   operations are **bit-exact** (zero tolerance) on the strict path, and so are `sum`, `mean`, `prod`, `dot`,
   `matmul` and `conv2d`, each in its [order](./ir.md#order-of-a-sum); the numeric-tolerance allowance below applies
   only to transcendental functions, whose cross-substrate bit-identity is on the roadmap.
5. **Document extensions**: Any additional functions MUST be clearly marked as extensions

Implementations MAY:

- Provide additional convenience functions beyond this list
- Offer performance-optimized variants (e.g., fused operations)
- Support additional dtypes as extensions (e.g., f16, bf16)

## Numeric precision

The tolerances below bound the **transcendental functions**, where a correctly-rounded implementation is on the
roadmap. This list is closed: `exp`, `log`, `log2`, `log10`, `pow`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2`,
`sinh`, `cosh`, `tanh`, `sigmoid` and `softmax`, with the Core IR operations of the same names. No other value has a
tolerance. **Scalar** IEEE-754 arithmetic (+ − × ÷ √) is
correctly-rounded and **bit-exact** (zero tolerance) on the strict no-FMA path —
run-to-run bit-identical and verified byte-identical across x86_64 + ARM64 on real hardware (CPU measured). GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026).

> **Reference compiler 0.10.9.** On x86-64 Linux, `sin`, `cos`, `exp`, `log` and `pow` of `std.detmath` give the `f64`
> nearest to the true value, for every argument that has a result, as the
> [change log](https://github.com/star-ga/mind/blob/v0.10.9/CHANGELOG.md#0109---2026-12-31) states. The other functions
> and the other systems have the tolerances below.

- **Scalar + − × ÷ √ (`f32`/`f64`)**: bit-exact (0 tolerance) on the strict path
- **`sum`, `mean`, `prod`, `dot`, `matmul`, `conv2d` (`f32`/`f64`)**: bit-exact (0 tolerance), `matmul` and
  `conv2d` in the order that their entries in [Core IR](./ir.md#linear-and-tensor-algebra) give, the others in the
  [order of a sum](./ir.md#order-of-a-sum)
- **f32 transcendental operations**: Error MUST be within 1e-6 relative tolerance or 1e-9 absolute
- **f64 transcendental operations**: Error MUST be within 1e-12 relative tolerance or 1e-15 absolute
- **Value of a floating-point operation**: within these tolerances, each operation gives the value of IEEE 754, NaN and
  the infinities included: `1.0 / abs(-0.0)` is infinity, and `atan2(-0.0, -1.0)` is -π. The exceptions are the order
  of [`min` and `max`](#basic-arithmetic), the bits of a NaN ([Canonical NaN](./types.md#canonical-nan)), and what this
  specification says for an operation itself: `relu` of a NaN is 0
- **Integer operations**: Exact (no approximation)
  - Overflow wraps at the width of the type ([Integer arithmetic](./language.md#integer-arithmetic)), so at every width
    the smallest value divided by -1 is that value, and the remainder is 0; an overflow in an expression made of
    literals only is refused ([Type of a literal](./types.md#type-of-a-literal))
  - A division or a remainder by zero makes the [defined stop](./memory.md#the-defined-stop)

Implementation evidence (informative): the reference implementation's fixed-order strict `f32` dot (length 4093) and 64×64 matrix-vector kernels carry committed output hashes that are identical for x86_64 AVX2 and ARM64 NEON (RFC 0015 section 5A.3, `c8efcf9a`); this covers those fixtures only. GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026); that result is for one program, not for these kernels.

## Versioning

Standard library functions are versioned with the specification:

- Core v1.0 includes all functions listed above
- Minor versions (v1.1, v1.2) MAY add new functions, MUST NOT remove or change signatures
- Deprecations MUST be marked for at least one minor version before removal in major version
- Breaking changes require major version bump (v2.0)
