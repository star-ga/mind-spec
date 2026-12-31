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

# Static Reverse-Mode Autodiff (Normative)

This chapter specifies the **Core v1 reverse-mode autodiff** pipeline that operates on canonical Core
IR. The rules align with the implemented behaviour in the public compiler
[`star-ga/mind`](https://github.com/star-ga/mind) and describe no additional proprietary features.

## Source form: the gradient attribute

A Core v1 source writes a gradient with the function attribute `#[grad(g, p1, ..., pk)]` before a function `f`
([Attributes](./language.md#attributes)). The attribute declares the function `g`:

- `g` has the [sizes](./shapes.md#sizes-of-a-function) and the parameters of `f`, with their names and types, in their
  order.
- `p1` to `pk` (at least one) name parameters of `f`, each once. The result of `f` MUST be a floating-point scalar
  (`f32`, `f64`, or a rank-0 tensor of one of them), and each named parameter MUST have the type `f32` or `f64` or a
  tensor type of the dtype `f32` or `f64`.
- The result of `g` is the gradient of the result of `f` with respect to the named parameters: for one named
  parameter it has the type of that parameter, and for k named parameters it is the tuple of their types, in the
  order of the attribute.
- `g` is an ordinary function of the module, and it is `pub` when `f` is `pub`. Its name MUST NOT be the name of
  another item of the module ([Module level](./language.md#module-level), [`E2720`](./errors.md#e2720-duplicate-name),
  and [`E2021`](./errors.md#e2021-bimap-generated-name-collision) for a function that the attribute `bimap` derives),
  and a call `g(args)` takes the arguments of `f`.
- The value of `g` is the reverse-mode gradient that this chapter defines over the Core IR of `f`. `g` is a function
  of the IR with a fixed signature, so its result is bit-identical on every backend by the same rule as every other
  function. This edition does not yet give the order in which three or more contributions to one gradient are added, nor
  the order of the product in the gradient of [`prod`](#reductions).
- The comparisons of [dimensions known only at run time](./shapes.md#dimensions-known-only-at-run-time) that `f` makes
  have no gradient and are no unsupported operation. `g` makes each of them too, in the order of `f`, before it computes
  a gradient, and stops where `f` stops.
- A call of a user function in `f` is replaced by the body of that function, so the gradient goes through the call. An
  implementation that does not provide this MUST refuse the source at check time with
  [`E5001`](./errors.md#e5001-unsupported-operation). A call that leads back to a function that is being replaced MUST
  be refused in the same way.

An attribute that breaks one of these rules MUST be refused at check time: a named parameter whose type has no
gradient with [`E5005`](./errors.md#e5005-non-differentiable-input), and a name that is no parameter of `f`, a
parameter that is named twice, or a function `f` whose result is not a floating-point scalar with
[`E2502`](./errors.md#e2502-invalid-attribute).

```mind
#[grad(dsq, x)]
fn sq(x: f64) -> f64 {
    return x * x;
}

fn main() -> i64 {
    let d = dsq(3.0);
    if d == 6.0 {
        return 0;
    }
    return 1;
}
```

`dsq` has the signature `fn dsq(x: f64) -> f64`, and `dsq(3.0)` is `6.0`, so the program returns 0.

> Reference pending ([DN-82](./core-v1-forms.md)): as of mindc 0.10.9 the reference compiler refuses the call of `dsq`
> with E2003.

```mind
#[grad(dloss, w)]
fn loss(w: Tensor<f32, [3]>, x: Tensor<f32, [3]>) -> f32 {
    return sum(w * x, [0], false);
}
```

`dloss` has the signature `fn dloss(w: Tensor<f32, [3]>, x: Tensor<f32, [3]>) -> Tensor<f32, [3]>`, and its value is
`x`.

The gradient attribute needs no function value: the gradient function has a written name and a fixed signature. The
entry points of the [`diff` module](./stdlib.md#diff-module), which take a function as a value, and the type `diff T`
([Differentiable types](./types.md#differentiable-types)) are not in Core v1. A source that writes `diff` in a type
position MUST be refused with [`E1105`](./errors.md#e1105-form-that-mind-writes-another-way) where the
implementation does not document the type `diff T` as an extension, and the message gives the attribute
`#[grad(g, p)]`.

## Model

- Autodiff runs over verified **Core IR modules**, not over source syntax.
- Gradient construction produces a **gradient module** containing primal and gradient instructions.
  Gradients are mapped by a deterministic association: `gradients : ValueId → ValueId` (i.e., a map
  from each differentiated primal `ValueId` to its gradient `ValueId`).
- The engine traverses the instruction list **in reverse order**, accumulating gradient contributions
  per `ValueId`. Canonicalisation is applied to the resulting module to ensure determinism.

A conceptual result container:

- `gradient_module`: the IR module containing gradient-producing instructions (and optionally primal
  copies where needed for data dependencies).
- `gradients`: a map from each differentiated primal `ValueId` to its gradient `ValueId`.

## Error space (`AutodiffError`)

Autodiff MUST signal deterministic errors using the following categories:

- **`UnsupportedOp { op }`**: an instruction lacks a derivative rule.
- **`Verification`**: the produced gradient module fails IR verification.
- **`InvalidAxis`**: reduction axes are out of range or inconsistent with shape semantics during
  gradient construction.
- **`UnsupportedShape`**: broadcasting or reduction shapes not supported by the current engine.

Errors are surfaced per module; autodiff MUST NOT silently drop gradients.

## Options and verification

Conceptually, gradient generation accepts **GradientOptions**:

- **Canonicalise**: ALWAYS enabled; gradients are canonicalised to a stable form.
- **Verify**: enabled by default. When disabled, verification MAY be skipped for performance, but
  canonicalisation still occurs and behaviour remains deterministic for well-formed inputs.

Options are described here abstractly; concrete API surface is implementation-specific.

## Derivative rules

Autodiff implements reverse-mode rules consistent with standard tensor calculus. The following sections
provide complete mathematical formulations for each Core v1 operation.

### Notation

- ∇\_y L: upstream gradient (gradient of loss L with respect to output y)
- ∂y/∂x: local derivative (derivative of output y with respect to input x)
- ∇\_x L = ∇\_y L · ∂y/∂x: downstream gradient via chain rule
- ⊙: elementwise (Hadamard) product
- `shape(x)`: shape of tensor x
- ⊗: outer product
- `ReduceSum(g, axes)`: sum gradient g along specified axes to restore original shape
- `broadcast_axes(shape(x), shape(y))`: the axes of `shape(y)` that broadcasting added to `shape(x)` or extended
  from size 1
- `Broadcast(x, shape)`: x extended to `shape` by the
  [broadcasting rules](./shapes.md#broadcasting)

### Constants

- **`ConstI64(value)`, `ConstF32(value)`, `ConstF64(value)`, `ConstTensor(...)`**
  - Constants have no inputs and do not participate in differentiation
  - Gradient: none (constants are not differentiated)

### Binary operations

- **Add: y = x₁ + x₂**
  - Forward: y = x₁ + x₂ (with broadcasting)
  - Gradient for x₁: ∇\_{x₁} L = ReduceSum(∇\_y L, broadcast\_axes(shape(x₁), shape(y)))
  - Gradient for x₂: ∇\_{x₂} L = ReduceSum(∇\_y L, broadcast\_axes(shape(x₂), shape(y)))
  - If no broadcasting occurred for an operand, gradient passes through unchanged
  - Example: x₁=\[2,1\], x₂=\[2,3\] → y=\[2,3\], then ∇\_{x₁} sums gradient over axis 1

- **Sub: y = x₁ - x₂**
  - Forward: y = x₁ - x₂ (with broadcasting)
  - Gradient for x₁: ∇\_{x₁} L = ReduceSum(∇\_y L, broadcast\_axes(shape(x₁), shape(y)))
  - Gradient for x₂: ∇\_{x₂} L = -ReduceSum(∇\_y L, broadcast\_axes(shape(x₂), shape(y)))
  - Note the negation for the right operand (∂y/∂x₂ = -1)

- **Mul: y = x₁ \* x₂**
  - Forward: y = x₁ ⊙ x₂ (elementwise with broadcasting)
  - Local derivatives: ∂y/∂x₁ = x₂, ∂y/∂x₂ = x₁
  - Gradient for x₁: ∇\_{x₁} L = ReduceSum(∇\_y L ⊙ Broadcast(x₂, shape(y)), broadcast\_axes(shape(x₁), shape(y)))
  - Gradient for x₂: ∇\_{x₂} L = ReduceSum(∇\_y L ⊙ Broadcast(x₁, shape(y)), broadcast\_axes(shape(x₂), shape(y)))
  - Product rule: each operand's gradient is upstream gradient times the other operand

- **Div: y = x₁ / x₂**
  - Forward: y = x₁ ⊘ x₂ (elementwise division with broadcasting)
  - Local derivatives: ∂y/∂x₁ = 1 / x₂, ∂y/∂x₂ = -y / x₂
  - The scaled upstream gradient is q = ∇\_y L ⊘ Broadcast(x₂, shape(y))
  - Gradient for x₁: ∇\_{x₁} L = ReduceSum(q, broadcast\_axes(shape(x₁), shape(y)))
  - Gradient for x₂: ∇\_{x₂} L = ReduceSum(-(q ⊙ y), broadcast\_axes(shape(x₂), shape(y)))
  - The operations have this order: first q, then its product with y, then the negation. Another order, such as a
    quotient by x₂ ⊙ x₂, gives other bits, and x₂ ⊙ x₂ can leave the range of the dtype where the result does not
  - A division by zero follows IEEE 754
  - Example: x₁ = 3.0, x₂ = 2.0 and ∇\_y L = 1.0 give 0.5 for x₁ and -0.75 for x₂

### Reductions

- **`Sum: y = Sum(x, axes, keepdims)`**
  - Forward: y = Σ\_{i ∈ axes} x\_i
  - Local derivative: ∂y/∂x\_j = 1 for all j
  - Gradient: ∇\_x L = ExpandToOriginalShape(∇\_y L, shape(x), axes, keepdims)
  - If `keepdims=true`: gradient has same rank as input with 1s at reduced axes; broadcast to restore
  - If `keepdims=false`: gradient has lower rank; insert 1s at reduced axes then broadcast
  - Implementation: uses `ExpandDims` if keepdims=false, then broadcasts gradient to input shape

- **`Mean: y = Mean(x, axes, keepdims)`**
  - Forward: y = (Σ\_{i ∈ axes} x\_i) / N where N = ∏\_{axis ∈ axes} shape(x)\[axis\]
  - Local derivative: ∂y/∂x\_j = 1/N for all j
  - Gradient: ∇\_x L = ExpandToOriginalShape(∇\_y L / N, shape(x), axes, keepdims)
  - Same expansion as Sum, after one division by N, the number of reduced elements converted to the dtype as in `Mean`;
    a multiplication by 1/N can give other bits

- **`prod: y = prod(x, axes, keepdims)`** (a library function, [Reductions](./stdlib.md#reductions))
  - Forward: y = ∏\_{i ∈ axes} x\_i
  - Local derivative: ∂y/∂x\_j is the product of the other elements x\_i with i ≠ j, and not the quotient y / x\_j, so
    it is right when an element is 0
  - Gradient: ∇\_x L = ExpandToOriginalShape(∇\_y L, shape(x), axes, keepdims) ⊙ ∂y/∂x

### Shape manipulation

- **`Reshape: y = Reshape(x, new_shape)`**
  - Forward: reinterprets tensor storage in new shape
  - Gradient: ∇\_x L = Reshape(∇\_y L, shape(x))
  - Reshape gradient back to original input shape

- **`Transpose: y = Transpose(x, permutation)`**
  - Forward: permutes axes according to permutation `perm`
  - Gradient: ∇\_x L = Transpose(∇\_y L, inverse\_perm)
  - Inverse permutation undoes the original transpose
  - If `perm = [2, 0, 1]`, then `inverse_perm = [1, 2, 0]`

- **`ExpandDims: y = ExpandDims(x, axes)`**
  - Forward: inserts singleton dimensions at specified axes
  - Gradient: ∇\_x L = Squeeze(∇\_y L, axes)
  - Removes inserted dimensions to restore original shape

- **`Squeeze: y = Squeeze(x, axes)`**
  - Forward: removes singleton dimensions at specified axes
  - Gradient: ∇\_x L = ExpandDims(∇\_y L, axes)
  - Reinserts squeezed dimensions

### Indexing and slicing

- **`Index: y = Index(x, indices)`**
  - Forward: extracts single element at multi-dimensional index
  - Gradient: ∇\_x L = ZeroTensor(shape(x)) with ∇\_y L placed at `indices` position
  - Scatter gradient back to indexed position; all other elements receive zero gradient

- **`Slice: y = Slice(x, starts, ends, steps)`**
  - Forward: extracts sub-tensor
  - Gradient: ∇\_x L = ZeroTensor(shape(x)) with ∇\_y L scattered to sliced region
  - Pad zeros outside sliced region; place upstream gradient in corresponding slice

- **`Gather: y = Gather(x, indices)`**
  - Forward: gathers elements using index tensor
  - Gradient: ∇\_x L = ScatterAdd(ZeroTensor(shape(x)), indices, ∇\_y L)
  - Scatter gradient values back to gathered positions; duplicate indices accumulate gradients

### Linear and tensor algebra

- **Dot: y = Dot(x₁, x₂)**
  - **Rank-1 × Rank-1** (inner product): y = Σᵢ x₁\[i\] · x₂\[i\]
    - ∇\_{x₁} L = ∇\_y L · x₂
    - ∇\_{x₂} L = ∇\_y L · x₁
  - **Rank-2 × Rank-1** (matrix-vector): y\[i\] = Σⱼ x₁\[i,j\] · x₂\[j\]
    - ∇\_{x₁} L = ∇\_y L ⊗ x₂ᵀ (outer product)
    - ∇\_{x₂} L = x₁ᵀ · ∇\_y L
  - **Rank-1 × Rank-2** (vector-matrix): y\[j\] = Σᵢ x₁\[i\] · x₂\[i,j\]
    - ∇\_{x₁} L = ∇\_y L · x₂ᵀ
    - ∇\_{x₂} L = x₁ᵀ ⊗ ∇\_y L (outer product)

- **MatMul: y = MatMul(x₁, x₂)** where x₁: \[..., M, K\], x₂: \[..., K, N\], `y: [..., M, N]`
  - Forward: batched matrix multiplication
  - Gradient for x₁: ∇\_{x₁} L = MatMul(∇\_y L, Transpose(x₂, last\_two\_axes))
    - ∇\_{x₁}\[..., i, k\] = Σⱼ ∇\_y L\[..., i, j\] · x₂\[..., k, j\]
    - If batch dimensions were broadcast, reduce gradient appropriately
  - Gradient for x₂: ∇\_{x₂} L = MatMul(Transpose(x₁, last\_two\_axes), ∇\_y L)
    - ∇\_{x₂}\[..., k, j\] = Σᵢ x₁\[..., i, k\] · ∇\_y L\[..., i, j\]
    - If batch dimensions were broadcast, reduce gradient appropriately

- **`Conv2d: y = Conv2d(input, filter, strides, padding)`**
  - Forward: 2D convolution NHWC format, with a filter that is not flipped
    ([Linear and tensor algebra](./ir.md#linear-and-tensor-algebra))
  - Gradient for `input`:
    - ∇\_{input} L = Conv2dBackwardInput(∇\_y L, filter, input\_shape, strides, padding)
    - Convolves gradient with flipped filter to distribute gradients back to input positions
  - Gradient for `filter`:
    - ∇\_{filter} L = Conv2dBackwardFilter(input, ∇\_y L, filter\_shape, strides, padding)
    - Convolves input with gradient to accumulate filter gradients
  - Implementation uses standard convolution backward formulas maintaining NHWC/HWCF layouts

### Activation and elementwise unary operations

- **`Relu: y = Relu(x)`**
  - Forward: `y[i] = x[i] if x[i] > 0 else 0`
  - Local derivative: ∂y/∂x = 1 if x > 0 else 0 (the value at x = 0 is 0)
  - Gradient: ∇\_x L = ∇\_y L ⊙ (x > 0)
  - Multiply upstream gradient by indicator function of positive inputs

- **`Neg: y = -x`**
  - Forward: `y = -x`
  - Local derivative: ∂y/∂x = -1
  - Gradient: ∇\_x L = -∇\_y L

- **`Exp: y = exp(x)`**
  - Forward: y = eˣ
  - Local derivative: ∂y/∂x = eˣ = y
  - Gradient: ∇\_x L = ∇\_y L ⊙ y
  - Multiply upstream gradient by forward output (efficient: reuse forward result)

- **`Log: y = log(x)`**
  - Forward: `y = ln(x)`
  - Local derivative: ∂y/∂x = 1/x
  - Gradient: ∇\_x L = ∇\_y L ⊙ (1/x)
  - Multiply upstream gradient by reciprocal of input

### Unsupported operations

The following operations trigger `AutodiffError::UnsupportedOp`, and the source MUST be refused at check time with
[`E5001`](./errors.md#e5001-unsupported-operation):

- **`Div` of integers**: the division is truncated, so it has no gradient. A `Div` of floating-point operands has the
  gradient of [Binary operations](#binary-operations).

Any other instruction not listed above MUST also trigger `AutodiffError::UnsupportedOp`.

A cast `e as T` has no derivative rule, but it is valid in `f` when no gradient goes through it. A gradient goes through
it when `e` depends on a parameter that the attribute names and the rules of this chapter carry a gradient from the
result of `f` back to the cast; they carry none to an index. With `#[grad(g, x)]` and an integer parameter `n`,
`x * n as f64` is valid, and its gradient for `x` is `n as f64`. When a gradient goes through a cast, the source MUST be
refused with `E5001` at the cast. Of casts that stand one inside the other, only the innermost one that a gradient
reaches is reported, because the others follow from it: `x as i64 as f64` gets one `E5001`, for `x as i64`.

A library function is differentiable when this chapter has its rule or its entry in the [Standard Library](./stdlib.md)
gives its derivative, as for `sigmoid`, or defines it by operations that have a rule, as for `flatten`; every other
library function MUST be refused in the same way. An implementation that does not provide a gradient that this
specification gives MUST refuse it in the same way. Implementations extending Core v1 with additional operations MUST
document their derivative rules or explicitly mark them as non-differentiable.

> **Implementation note (2025):** Conv2d gradients are fully implemented in `star-ga/mind` (compiler
> autodiff, IR lowering, and tests). See the gradient rules in [Linear and tensor algebra](#linear-and-tensor-algebra).

## Determinism

- Input IR is canonicalised and verified before autodiff.
- Generated gradient IR is canonicalised. For a fixed compiler version, identical input modules MUST
  produce **bit-for-bit identical** gradient modules.
- Error reporting is deterministic with stable categorisation as described above.
