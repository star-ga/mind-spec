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

# Core Intermediate Representation (Normative)

This document defines the **Core IR** used by the public MIND compiler and runtime implementations.
The IR is the canonical interchange format between the surface language, the static autodiff engine,
MLIR lowering, and backend runtimes.

The specification describes only the deterministic, publicly implemented behaviour in
[`star-ga/mind`](https://github.com/star-ga/mind). It does not reference private infrastructure or
undocumented extensions.

## IR module model

A Core IR module is a **flat, ordered list of instructions**. Basic blocks and control-flow graphs
are out of scope for Core v1 and MUST NOT appear in canonical modules.

### Values and `ValueId`

- Each instruction may produce zero or more **values** identified by abstract `ValueId`s.
- `ValueId`s form a **totally ordered** set; the order reflects creation order and is used for
  canonicalisation. The ordering is abstract and does not expose internal fields.
- **Single-definition invariant**: every `ValueId` is defined exactly once.
- A conceptual **freshness** rule assigns the next available `ValueId` when an instruction produces
  outputs. Implementations MAY allocate identifiers differently, but MUST preserve ordering for
  equivalent programs.

### Module contents

A module declares:

- **Inputs/Outputs**: distinguished values marking the externally visible interface of the module.
- **Instruction list**: the ordered instructions that produce all internal and output values.

Modules MUST be serialisable to a stable textual form. Canonicalisation (below) establishes the
canonical ordering expected by downstream pipelines.

### `CoreOperation` structure

The reference tooling models each instruction as a `CoreOperation` record:

```text
CoreOperation ::= {
    value_id: int,
    opcode: str,
    operands: [int],
    attributes: Dict[str, Any],
    result_type: str
}
```

`value_id`s follow the freshness rule described above to maintain SSA-style ordering. Attributes are
kept generic so verifier-visible metadata (for example, tensor shape and dtype) can be attached
deterministically. The textual encoding below renders this record in a stable order suitable for
round-tripping in tests and debugging tools.

### Reference encoding

The reference compiler exposes a minimal textual encoding to aid debugging and unit testing. The
encoding follows the ordered instruction list model described above:

- **Header**: the text starts with the line `mic@1` ([Format detection](./ir-stability.md#format-detection)).
- **Inputs**: each module input materialises as an `Input` instruction carrying a `name` attribute
  and the declared tensor type (dtype plus shape). Inputs appear first and receive the lowest
  `ValueId`s.
- **Operations**: instructions render as `%<id> = <Opcode> (<operands>) {attrs} : <type>`, where `<id>` is the
  `value_id` in decimal digits. Attribute braces are omitted when empty and operand lists are
  comma-separated. Result types record the verifier-visible tensor type.
- **Outputs**: the module records output value identifiers explicitly to satisfy the interface
  contract. When serialised, outputs appear as a trailing `outputs: %<id>, ...` list.

This encoding is intentionally small and lossless so that translators from the surface language can
round-trip canonical modules during conformance testing.

### Surface language lowering

The reference translation pipeline from surface expressions to Core IR is deterministic:

1. **Inputs**: free variables materialise as `Input` instructions with explicit tensor metadata.
2. **Literals**: scalar and tensor literals emit `ConstTensor` instructions that embed dtype and shape
   in attributes.
3. **Operations**: language operators lower directly to the Core IR instruction set, applying
   type-directed validation (broadcasting, dtype equality, matmul dimension checks) before emission.
4. **Outputs**: the final produced `ValueId` is recorded as a module output to satisfy the
   single-definition invariant.

This lowering process reuses the type system rules in [Types](./types.md) so that invalid programs are
rejected before IR is emitted.

## Instruction set and semantics

The following instructions constitute the Core v1 surface of Core IR. Unless stated otherwise, all
instructions operate on tensors with explicit **dtype** and **shape** metadata. Dtypes and shape
rules are defined in [Shapes and Tensor Semantics](./shapes.md).

For each instruction, inputs MUST reference existing values and outputs MUST respect the shape/dtype
constraints described here. Behaviour outside these rules is **verification failure** unless marked
as implementation-defined.

The [`E4xxx` codes](./errors.md#e4xxx-verification-errors) are for IR text only. A source whose call or operator
breaks one of these rules MUST be refused at check time with the `E2xxx` or `E3xxx` code of the fault: two operands of
different dtypes with [`E2004`](./errors.md#e2004-dtype-mismatch-in-binary-operation), a dtype that the operation does
not take with [`E2005`](./errors.md#e2005-invalid-dtype-for-operation), an index list, or a list of slice bounds or
steps, whose length is not the rank, and a list of strides whose length is not 2, with
[`E3002`](./errors.md#e3002-rank-mismatch), a stride that is not a constant expression with
[`E3018`](./errors.md#e3018-slice-bound-or-stride-that-is-not-constant), a stride that is not positive with
[`E3017`](./errors.md#e3017-slice-step-or-stride), two channel counts that differ with
[`E3003`](./errors.md#e3003-dimension-mismatch), and an axis that a reduction or `squeeze` names twice with
[`E3005`](./errors.md#e3005-duplicate-axis).

### Constants

- **`ConstI64(value: i64) -> ValueId`**
  - Produces a scalar `i64` tensor (rank-0) with the literal `value`.
  - **Shape rules**: output shape is `[]` (rank-0 scalar)
  - **Dtype rules**: output dtype is always `i64`
  - **Semantics**: the output tensor contains exactly one element with value `value`
- **`ConstF32(value: f32) -> ValueId`**
  - Produces a scalar `f32` tensor (rank-0) with the literal `value`.
  - **Shape rules**: output shape is `[]` (rank-0 scalar)
  - **Dtype rules**: output dtype is always `f32`
- **`ConstF64(value: f64) -> ValueId`**
  - Produces a scalar `f64` tensor (rank-0) with the literal `value`.
  - **Shape rules**: output shape is `[]` (rank-0 scalar)
  - **Dtype rules**: output dtype is always `f64`
- **`ConstTensor(data: tensor literal, dtype: DType, shape: Shape) -> ValueId`**
  - Produces a tensor with the literal `data`. The literal encodes shape and dtype explicitly.
  - **Shape rules**: output shape is the declared `shape` attribute
  - **Dtype rules**: output dtype is the declared `dtype` attribute
  - **Verification**:
    - The literal data MUST match the declared dtype and shape
    - Element count in data MUST equal the product of shape dimensions
    - All elements MUST be valid values for the declared dtype
    - Mismatches are verification failures

### Binary operations

- **`BinOp(op: Add|Sub|Mul|Div, lhs, rhs) -> ValueId`**
  - Inputs: two tensors broadcastable under the rules in [Shapes](./shapes.md#broadcasting).
  - Dtypes: operands MUST share a dtype; mixing dtypes is a verification failure.
  - Output: tensor with broadcasted shape as defined in [Shapes](./shapes.md#broadcasting).
  - For canonicalisation ordering, operands of **commutative** `BinOp`s (such as `Add`, `Mul`) are
    ordered by ascending `ValueId`. Only `Add` (and other truly commutative operations) are treated
    as commutative; `Sub` and `Div` are **not** commutative, and their operand order MUST be
    preserved.
  - An integer `Add`, `Sub`, `Mul` or `Div` has the width of the dtype, and an overflow wraps ([Integer
    arithmetic](./language.md#integer-arithmetic)).
  - An integer `Div` rounds toward zero: -7 divided by 2 is -3. By zero it makes the
    [defined stop](./memory.md#the-defined-stop).
  - `Div` is supported in IR and MLIR lowering but **autodiff is NOT supported** for division;
    attempting to differentiate through Div is refused at check time
    ([Unsupported operations](./autodiff.md#unsupported-operations)).

### Reductions

- **`Sum(input, axes: [i32], keepdims: bool) -> ValueId`**
  - Computes the sum of tensor elements along specified axes.
  - **Shape rules**:
    - If `keepdims = true`: output shape has `1` at each reduced axis position
    - If `keepdims = false`: output shape removes all reduced axes
    - Empty `axes` denotes full reduction to scalar `[]` (regardless of keepdims)
    - Example: `Sum([3, 4, 5], axes=[1], keepdims=false) → [3, 5]`
    - Example: `Sum([3, 4, 5], axes=[1], keepdims=true) → [3, 1, 5]`
  - **Dtype rules**: output dtype equals input dtype; an integer sum wraps at the width of the dtype
  - **Verification**:
    - All axis indices MUST be in range `[-rank, rank)`
    - Duplicate axes are verification failures
    - Negative axis indices are supported: `-1` refers to the last axis, `-2` to second-to-last, etc.
      Internally normalized via `axis = axis + rank` when `axis < 0`
  - **Empty axis**: the sum is 0 ([Empty axes](#empty-axes))
  - **Order** of a floating-point sum: [Order of a sum](#order-of-a-sum)
- **`Mean(input, axes: [i32], keepdims: bool) -> ValueId`**
  - Computes the arithmetic mean of tensor elements along specified axes.
  - **Shape rules**: same as `Sum` (see above)
  - **Dtype rules**: output dtype equals input dtype
  - **Semantics**:
    - Divides by the number of elements reduced (product of reduced dimension extents)
    - NOT by the count of axes
    - Example: `Mean([2, 3, 4], axes=[1,2]) divides by 3*4=12`
    - An integer `Mean` divides the sum, which wraps as that of `Sum` does, by the exact count of the elements, toward
      zero as an integer `Div` does, also where the dtype cannot hold the count: over 4294967296 elements of the dtype
      `i32` it divides by 4294967296 and makes no defined stop
  - **Order**: same as `Sum`, then one division ([Order of a sum](#order-of-a-sum))
  - **Verification**: same as `Sum`
  - **Empty axis**: no value ([Empty axes](#empty-axes))

#### Empty axes

An axis of extent 0 that a reduction reduces is an **empty axis**. Over an empty axis `Sum` and the library function
`sum` give 0, and the library function `prod` gives 1, at each position of the result. `Mean` and the library
functions `mean`, `max` and `min` ([Reductions](./stdlib.md#reductions)) have no value over an empty axis: such a
reduction MUST be refused at check time with [`E3004`](./errors.md#e3004-invalid-axis) when the type gives the extent 0
of a reduced axis as a number, and makes the [defined stop](./memory.md#the-defined-stop) at run time otherwise, whose
diagnostic names `E3004`.

#### Order of a sum

A floating-point addition rounds, so the order of the additions decides the value. `Sum`, the sum in `Mean`, a `Dot`
with a rank-1 operand and the sum in the library function `softmax`
([Activation functions](./stdlib.md#activation-functions)) MUST give the value of this order, on every target. It holds
for each position of the result alone, over the elements that are reduced to this position, in row-major order of their
indices (the last axis changes fastest); the elements of a `Dot` are the products, in ascending order of the contracted
index.

1. **Blocks.** The elements are cut, from the first on, into blocks of 4096; the last block has the 1 to 4096 elements
   that are left.
2. **Lanes.** The first `8 * q` elements of a block of `m` elements, with `q = floor(m / 8)`, go to 8 lanes. Lane `k`,
   from 0 to 7, starts with +0.0 and adds the elements `k`, `8 + k`, `16 + k` and so on, in this order.
3. **Block sum.** The block sum starts with lane 0, adds the lanes 1 to 7 in this order, and then the elements of the
   block from `8 * q` on in their order.
4. **Join.** The sum of one block is its block sum. The sum of `b` blocks, with `b` above 1, is the sum of the first
   `p` blocks plus the sum of the other `b - p` blocks, where `p` is the largest power of two below `b`; both sums
   follow this step.

The order is that of one call: `sum(t)` and `sum(sum(t, [1]), [0])` can differ in the last bits. The library function
`prod` ([Reductions](./stdlib.md#reductions)) MUST give the value of the same four steps with a multiplication in
place of each addition and 1.0 in place of the +0.0 at the start of a lane. The float reductions of the module
`std.blas` (`dot_f32`, `dot_f32_v`, `dot_l1_f32`, `dot_l1_f32_v`, and `matmul_rmajor_f32` and `matmul_rmajor_f32_v`,
the product of a matrix and a vector, for each element of the result) follow the same order.

The sum of no elements is +0.0, and the `prod` of no elements is 1.0. Each product and each addition is rounded to the
dtype, to nearest, ties to even, with no wider type and no fused multiply-add. A floating-point `Mean` then divides once
by the count of the elements, converted to the dtype as `as` converts it ([Casts](./language.md#casts)).

A sum is never -0.0: the sum of elements that are all -0.0 is +0.0. Up to 15 elements the sum is that of a loop that
starts with 0.0 and adds the elements from left to right, and a `prod` that of a loop that starts with 1.0. An integer
sum or product wraps at the width of the dtype, so every order gives the same value.

Three examples on `f32`:

- 16 elements, `x[0]` is 16777216.0, `x[8]` is -16777216.0, and the others are 1.0: lane 0 is 0.0, the other lanes are
  2.0, and the sum is 14.0. From left to right it is 7.0.
- 12289 elements, `x[0]` is 16777216.0, `x[4096]`, `x[8192]` and `x[12288]` are 1.0, and the others are 0.0: the sum is
  `(16777216.0 + 1.0) + (1.0 + 1.0)`, which is 16777218.0. From left to right it is 16777216.0.
- 16 elements of a `prod`, `x[0]` and `x[1]` are 2^100, `x[8]` is 2^-100, and the others are 1.0: lane 0 is 1.0, lane 1
  is 2^100, and the product is 2^100. From left to right it is infinity.

**Implementation status (informative).** The order in the reference implementation has not been measured.

### Shape manipulation

- **`Reshape(input, new_shape: [i64]) -> ValueId`**
  - Reshapes a tensor to a new shape while preserving element count and order.
  - **Shape rules**: output shape is `new_shape`
  - **Dtype rules**: output dtype equals input dtype (reshape does not change dtype)
  - **Verification**:
    - Element count MUST be preserved: `product(input.shape) == product(new_shape)`
    - Every entry of `new_shape` other than the marker `-1` is a dimension and MUST NOT be negative; a
      dimension of size 0 is valid ([Index bounds](#index-bounds))
    - Exactly one entry MAY be the marker `-1`, which is not a dimension: the dimension at its position is computed as
      `product(input.shape) / product(other_dimensions)`; when another entry is 0, or the division has
      a rest, the dimension at the marker cannot be computed: this is a fault of the code
      [`E3007`](./errors.md#e3007-element-count-mismatch), at check time or
      [at run time](./shapes.md#dimensions-known-only-at-run-time)
    - More than one `-1` in `new_shape` is a verification failure; no marker can be computed then, and a source MUST be
      refused with `E3007`
    - Element count mismatch is a verification failure
- **`Transpose(input, permutation: [i64]) -> ValueId`**
  - Permutes the dimensions of a tensor according to the given permutation.
  - **Shape rules**: `output.shape[i] = input.shape[permutation[i]]` for all i
  - **Dtype rules**: output dtype equals input dtype
  - **Verification**:
    - Permutation length MUST equal input rank
    - Permutation MUST contain each axis index in `[0, rank)` exactly once
    - Duplicate or out-of-range indices are verification failures
  - **Example**: `Transpose([2, 3, 4], perm=[2, 0, 1]) → [4, 2, 3]`
- **`ExpandDims(input, axes: [i64]) -> ValueId`**
  - Inserts singleton dimensions (size `1`) at the specified axis positions.
  - **Shape rules**: output rank is `input.rank + len(axes)`; new dimensions have size `1`
  - **Dtype rules**: output dtype equals input dtype
  - **Semantics**:
    - Axes are inserted sequentially in ascending order of axis value
    - Each insertion shifts subsequent axis positions
    - After all insertions, output has size `1` at each specified axis
  - **Verification**:
    - Each axis MUST be in range `[0, current_rank]` at insertion time
    - Duplicate axes MAY be allowed if they refer to different positions after prior insertions
    - Out-of-range axes are verification failures
  - **Example**: `ExpandDims([3, 4], axes=[0, 2]) → [1, 3, 1, 4]`
- **`Squeeze(input, axes: [i64]) -> ValueId`**
  - Removes dimensions of size `1` at the specified axis positions.
  - **Shape rules**: output rank is `input.rank - len(axes)`; specified dimensions are removed
  - **Dtype rules**: output dtype equals input dtype
  - **Verification**:
    - All specified axes MUST reference dimensions with size exactly `1`
    - Axis indices MUST be in range `[0, rank)`
    - Duplicate axes are verification failures
    - Squeezing a dimension with size ≠ 1 is a verification failure
  - **Example**: `Squeeze([1, 3, 1, 4], axes=[0, 2]) → [3, 4]`

### Indexing and slicing

- **`Index(input, indices: [i64]) -> ValueId`**
  - Extracts a single element from the input tensor at the specified multi-dimensional index.
  - **Shape rules**: output is a rank-0 scalar `[]`
  - **Dtype rules**: output dtype equals input dtype
  - **Semantics**: Index(input, \[i₀, i₁, ..., iₙ₋₁\]) returns input\[i₀, i₁, ..., iₙ₋₁\]
  - **Verification**:
    - Index list length MUST equal input rank
    - Length mismatch is a verification failure
  - **Bounds**: [Index bounds](#index-bounds)
- **`Slice(input, starts: [i64], ends: [i64], steps: [i64]) -> ValueId`**
  - Extracts a sub-tensor using range-based slicing along each dimension.
  - **Shape rules**: `output.shape[i] = max(0, ceil((ends[i] - starts[i]) / steps[i]))` for each dimension i
  - **Dtype rules**: output dtype equals input dtype
  - **Semantics**: slices along dimension `i` from `starts[i]` (inclusive) to `ends[i]` (exclusive)
    with stride `steps[i]`
  - **Verification**:
    - Lengths of `starts`, `ends`, and `steps` MUST all equal input rank
    - All `steps[i]` MUST be positive
    - Length mismatch, or a step of zero or below ([`E4008`](./errors.md#e4008-invalid-slice-step)), is a verification
      failure
  - **Runtime behaviour**:
    - Bounds: [Index bounds](#index-bounds)
    - Negative `steps` (reverse slicing) are NOT supported. In a source the step is constant and is checked at check
      time ([Indexing a tensor](./shapes.md#indexing-a-tensor))
    - Empty slices (where ends\[i\] ≤ starts\[i\] for positive step) produce size-0 dimensions
- **`Gather(input, indices: Tensor<i32|i64>) -> ValueId`**
  - Gathers elements from input using an index tensor.
  - **Shape rules**:
    - If `indices` has shape \[I₀, I₁, ..., Iₖ\] and `input` has shape \[D₀, D₁, ..., Dₘ\]
    - Output shape is \[I₀, I₁, ..., Iₖ, D₁, D₂, ..., Dₘ\]
    - Indices tensor indexes into the first dimension of input
  - **Dtype rules**:
    - Indices tensor MUST have dtype `i32` or `i64`
    - Output tensor has the same dtype as input
  - **Semantics**: output\[i₀, ..., iₖ, d₁, ..., dₘ\] = input\[indices\[i₀, ..., iₖ\], d₁, ..., dₘ\]
  - **Verification**:
    - Indices tensor MUST have integer dtype (i32 or i64)
    - Non-integer indices dtype is a verification failure
  - **Runtime behaviour**:
    - Bounds: [Index bounds](#index-bounds)

### Index bounds

No operation of the language gives an undefined value. An index or a slice bound that is outside its axis MUST be
refused at check time with [`E3011`](./errors.md#e3011-index-outside-its-axis) exactly when it is an integer literal
alone or after a unary `-` ([Literals](./lexical.md#literals)), with or without parentheses around it (one pair or
more), or, for a slice bound, any constant expression, and it is negative or the type gives the extent of the axis as a
number; every other index or slice bound that is outside its axis makes the [defined stop](./memory.md#the-defined-stop)
at run time with [`E6001`](./errors.md#e6001-out-of-bounds-index), and an implementation refuses no other index or slice
bound at check time for its value. On `a: [i64; 4]`, `a[4]`, `a[-1]`, `a[(4)]` and `a[0:2 + 3]` are refused at check
time, and `a[2 + 2]` and `a[i]` with `i = 4` pass the check and make the defined stop. On `xs: Vec<i64>`, whose type
gives no extent, `xs[-1]` is refused at check time too, and so are `xs.get(-1)` and `xs.set(-1, 1)`: the argument `i` of
these methods is an index. An item of the list of `index(t, [i, j])` is an index, so `index(t, [5])` on the extent 2 is
refused at check time. A bound of a tensor slice in a source MUST be a constant expression ([Indexing a
tensor](./shapes.md#indexing-a-tensor)). An index is outside its axis when it is negative or not less than the extent of
the axis, and a slice bound when it is negative or greater than the extent. No bound is clamped, and no index counts
from the end. A dimension of size 0 is valid (an empty slice gives one); a negative dimension MUST be refused with
[`E3006`](./errors.md#e3006-negative-dimension), and a negative dimension that is known only at run time makes the
defined stop, whose diagnostic names `E3006`.

### Linear and tensor algebra

- **`Dot(lhs, rhs) -> ValueId`**
  - Inputs: rank-1 or rank-2 tensors with compatible inner dimensions.
  - **Shape rules**:
    - Rank-1 × Rank-1: \[n\] · \[n\] → \[\] (scalar inner product)
    - Rank-2 × Rank-1: \[m, n\] · \[n\] → \[m\] (matrix-vector product)
    - Rank-1 × Rank-2: \[m\] · \[m, n\] → \[n\] (vector-matrix product)
    - Rank-2 × Rank-2: delegates to MatMul
  - **Order** with a rank-1 operand: [Order of a sum](#order-of-a-sum). It is not the order of `MatMul`, so a `Dot` and
    a `MatMul` of the same numbers can differ in the last bits
  - **Dtype rules**: both operands MUST have the same dtype; output has the same dtype.
  - **Verification**: inner dimensions MUST match; mismatches are verification failures.
- **`MatMul(lhs, rhs) -> ValueId`**
  - Inputs: matrices (or batched matrices) with compatible inner dimensions. Inputs MUST each have
    rank ≥ 2; leading batch dimensions broadcast following [broadcasting](./shapes.md#broadcasting).
  - **Shape rules**:
    - `lhs: [...batch_lhs, M, K]`
    - `rhs: [...batch_rhs, K, N]`
    - `output: [...Broadcast(batch_lhs, batch_rhs), M, N]`
  - **Order**: each output element starts with +0.0 and adds its products from left to right, in ascending order of the
    index on K, with the rounding of [Order of a sum](#order-of-a-sum), but not in the blocks and lanes of that order,
    which a `Dot` with a rank-1 operand has
  - **Dtype rules**: both operands MUST have the same dtype; output has the same dtype.
  - **Verification**:
    - Both inputs MUST have rank ≥ 2
    - Contracting dimension K MUST match: `lhs.shape[-1] == rhs.shape[-2]`
    - Batch dimensions MUST be broadcast-compatible
    - Rank < 2 or K mismatch are verification failures
- **`Conv2d(input, filter, strides: [i64], padding: Padding) -> ValueId`**
  - Input format: **NHWC** `[batch, height, width, channels_in]`
  - Filter format: **HWCF** `[kernel_height, kernel_width, channels_in, channels_out]`
  - **Shape rules**:
    - Input: `[N, H_in, W_in, C_in]`
    - Filter: `[H_k, W_k, C_in, C_out]`
    - Output: `[N, H_out, W_out, C_out]`
    - `Valid` padding: `H_out = floor((H_in - H_k) / stride_h) + 1` and
      `W_out = floor((W_in - W_k) / stride_w) + 1`
    - `Same` padding: `H_out = ceil(H_in / stride_h)` and `W_out = ceil(W_in / stride_w)`
    - `Custom` padding: `H_out = floor((H_in + pad_h - H_k) / stride_h) + 1` and
      `W_out = floor((W_in + pad_w - W_k) / stride_w) + 1`, where `pad_h` and `pad_w` are the sum of the two
      padding values of the height pair and of the width pair
  - **Dtype rules**: input and filter MUST have the same dtype; output has the same dtype.
  - **Semantics**: the filter is not flipped. `output[n, i, j, c]` is the sum over all `h`, `w` and `k` of
    `input[n, i * stride_h + h - pad_top, j * stride_w + w - pad_left, k] * filter[h, w, k, c]`, where a position
    outside the input counts as 0. The image `[1, 2, 3]` of height 1 and the filter `[2, 5]` give `[12, 19]`.
    Each output element adds its products as `MatMul` does, in row-major order of `[h, w, k]`.
    - `Valid` padding: `pad_top` and `pad_left` are 0
    - `Same` padding: the padding of the height is `max(0, (H_out - 1) * stride_h + H_k - H_in)`, and `pad_top` is half
      of it, rounded down, so an odd pad goes to the end (the bottom, and for the width the right); `pad_left` follows
      in the same way from the width
    - `Custom` padding: `pad_top` and `pad_left` are the first values of the height pair and of the width pair
  - **Verification**:
    - Input MUST have rank 4
    - Filter MUST have rank 4
    - Channels MUST match: `input.shape[3] == filter.shape[2]`
    - Strides MUST have length 2 with positive values
    - Padding MUST be Valid, Same, or Custom with 2 pairs of non-negative integers
    - Channel mismatch or invalid strides/padding are verification failures

### Activation and elementwise unary operations

- **`Relu(input) -> ValueId`**
  - Computes rectified linear unit elementwise: `x` where `x` is greater than 0, else 0 (a NaN gives 0)
  - **Shape rules**: output shape equals input shape (no broadcasting)
  - **Dtype rules**: input MUST be a floating-point dtype (f32 or f64); output has the same dtype.
    Integer dtypes MAY be supported as an extension but are not required for Core v1 conformance.
  - **Semantics**: `Relu(x)[i] = x[i] if x[i] > 0 else 0` for all indices i
- **`Neg(input) -> ValueId`**
  - Computes elementwise negation: `-x`
  - **Shape rules**: output shape equals input shape
  - **Dtype rules**: input MUST be a numeric dtype; output has the same dtype
  - **Semantics**: `Neg(x)[i] = -x[i]` for all indices i
- **`Exp(input) -> ValueId`**
  - Computes elementwise exponential: eˣ (e to the power `x`)
  - **Shape rules**: output shape equals input shape
  - **Dtype rules**: input MUST be a floating-point dtype; output has the same dtype
  - **Semantics**: `Exp(x)[i] = exp(x[i])` for all indices i
- **`Log(input) -> ValueId`**
  - Computes elementwise natural logarithm: `ln(x)`
  - **Shape rules**: output shape equals input shape
  - **Dtype rules**: input MUST be a floating-point dtype; output has the same dtype
  - **Semantics**: `Log(x)[i] = ln(x[i])` for all indices i
  - **Runtime behaviour**: `Log(x)` follows IEEE 754: the logarithm of 0 is negative infinity, and the logarithm of a
    negative number is the [canonical NaN](./types.md#canonical-nan)

## Canonicalisation

Before optimisation, autodiff, or lowering, modules MUST be **canonicalised**:
- **Operand ordering**: operands of commutative `BinOp`s (`Add`, `Mul`, etc.) are ordered by
  ascending `ValueId`. Non-commutative operations such as `Sub` and `Div` MUST NOT have their
  operands reordered.
- **Constant folding**: evaluable `ConstI64`, `ConstTensor`, and `BinOp` expressions MAY be folded
  when safe. A folded value is the value of the operation at the width of its dtype. Implementations MUST NOT fold
  operations that would result in unsafe or undefined behaviour; those remain unfused.
- **Dead instruction pruning**: instructions whose outputs are unused and are not declared module
  outputs or referenced by gradient outputs MAY be removed. An instruction that can make the
  [defined stop](./memory.md#the-defined-stop) is never unused and MUST NOT be removed.

All downstream pipelines (autodiff, MLIR lowering, runtime execution) assume inputs are verified and
canonical.

## Verification

A verifier MUST reject IR modules that violate the following rules:

1. **Definition/Use discipline**: every operand references a previously defined `ValueId`; each
   `ValueId` is defined exactly once.
2. **Interface validity**: all declared outputs reference existing values.
3. **Shape and dtype consistency**: instructions follow the constraints described above, including
   reshape element-count preservation, transpose permutation length, tensor dimensions that are not negative, and
   broadcast/matmul rules from [Shapes](./shapes.md).
4. **Conv2d constraints**:
   - Input is NHWC; filter is `[H_k, W_k, C_in, C_out]`.
   - `input.shape[3] == filter.shape[2]`.
   - Strides and padding conform to the implemented rules; unsupported combinations are
     implementation-defined but MUST be diagnosed if the runtime cannot execute them.

Behaviour not explicitly described is **implementation-defined** and MUST be documented by the
implementing compiler. Verification failures MUST be surfaced deterministically.
