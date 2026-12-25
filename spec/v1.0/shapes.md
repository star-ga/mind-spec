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

# Shapes and dtypes

This chapter describes the shape and dtype lattice for Core v1 programs and the
rules used by the Core v1 shape engine for elementwise operations, reductions
and matrix multiplication.

Shapes and dtypes are **device-agnostic**: the same rules apply to the CPU baseline and the optional GPU profile.

## Tensor ranks and shapes

- A *tensor* has a **rank** (number of dimensions) and a **shape** (an ordered
  list of extents, one per dimension).
- Scalars are treated as **rank-0** tensors with an empty shape `[]`.
- Vectors and matrices are rank-1 and rank-2 respectively.

Formally, a shape is a finite sequence of integers that are not negative. A dimension of size 0 is valid (an
empty slice gives one); a negative dimension MUST be refused at check time with
[`E3006`](./errors.md#e3006-negative-dimension), and a negative dimension that is known only at run time makes
the defined stop, whose diagnostic names `E3006` ([Index bounds](./ir.md#index-bounds)):

```text
Shape = [d_0, d_1, ..., d_{n-1}]   where each d_i ∈ ℕ (0 included)
Rank(Shape) = n
```

A dimension of a type that a source writes is known at check time, or it is a size that the function declares
([Sizes of a function](#sizes-of-a-function)); such a type has no other symbolic or unknown dimension in Core v1
([The tensor type](#the-tensor-type)). A shape argument of a constructor function gives the shape of the result at
check time when each item of its list is an integer literal, alone or after a unary `-`, the name of a `const`, or a
size of the function: `zeros([2])` has the shape `[2]`, and `zeros([N])` with a size `N` has the shape `[N]`.
A dimension that a program computes at run time (for example `zeros([n])` with a parameter `n`) is a value, not a
dimension of a type; the next section gives its rules.

The verifier rejects tensors with a negative dimension; a negative dimension that
is known only at run time makes the defined stop. Scalars remain
rank-0 tensors with an empty `[]` shape and therefore have no dimension to
check.

### Dimensions known only at run time

At check time each dimension of a tensor is a number, a [size of the function](#sizes-of-a-function), or known only at
run time. Each dimension of a shape is decided alone. In the result of an operation a dimension is a number or a size in
these cases:

- an item of a shape list, or the count of `eye` or `linspace`, that is an integer literal, alone or after a unary `-`,
  the name of a `const` or a size, each with or without parentheses around it: `zeros([n, 3])` with a parameter `n` has
  the second dimension 3;
- an axis that the result takes from an operand as it is: one that an index or a slice does not name or that a slice
  names with `:` alone, that a reduction, `squeeze`, `transpose` or `expand_dims` leaves, that `concat` or `stack` does
  not join, the shape of the indices and the later axes in `gather`, the batch and the channels in `conv2d`, and the
  outer dimensions in `matmul` and `dot`, and every axis of an elementwise operation and of `softmax`;
- an axis of a slice whose stop is written, where a start that is left out is 0: `x[0:2]` and `x[:2]` have the
  dimension 2;
- the 1 that `expand_dims` or `keepdims` sets, and the count of the tensors of a `stack`;
- a dimension that the shape rule of the operation computes from dimensions, slice bounds and strides that are all
  numbers: `x[1:]` on the shape `[5]` has the dimension 4.

Every other dimension is known only at run time: the one of `zeros([n])` and `zeros([2 + 3])`, of `arange`, of `x[1:]`
and `x[0:]` on the shape `[N]`, of `flatten(w)` on the shape `[M, K]`, of the marker `-1` in a `reshape` of a shape with
a size, and the height and the width that `conv2d` computes from a size, also with the stride 1. No type can write such
a dimension, and a tensor that has one is valid.

**Axes.** An axis, a list of axes, a permutation and `keepdims` decide which dimensions the result has. They MUST be
constant expressions, and another one MUST be refused at check time with [`E3004`](./errors.md#e3004-invalid-axis):
`sum(x, [k], false)` with a parameter `k` is refused.

**Comparison.** Two ranks, and two dimensions that are each a number or a size, are compared at check time. When one
of two dimensions is known only at run time, no rule refuses the two shapes for it, and the program compares the
values when it runs the operator, the function, the call, the `return`, the binding or the assignment that needs them
equal. An `==` or `!=` on two compound values compares the dimensions of a part when the comparison reaches that part
([Operand and condition types](./language.md#operand-and-condition-types)). The tensors of the list that a call of
`concat` or `stack` writes are operands of the call. A difference makes the [defined
stop](./memory.md#the-defined-stop), whose diagnostic names [`E3003`](./errors.md#e3003-dimension-mismatch), and for
an axis of `squeeze` that is not 1 [`E3009`](./errors.md#e3009-squeeze-dimension-not-1). The result has the one of the
two that is a number or a size: `p + r` on the shape `[N]` and a dimension known only at run time has the shape `[N]`.
When both are known only at run time, so is the dimension of the result.

**Places.** A place, such as a binding, a field or an element, has the dimensions of its type, written or inferred:
after `let mut t = x;` with an `x` of the shape `[N]`, `t = x[1:];` compares and stops. A place whose dimension is known
only at run time takes every value for it. A parameter of a library method whose type is the type parameter of the value
in front of the `.` is a place of that type: `o.unwrap_or(x)` compares `x` with the type that `o` holds, also when it
does not use `x`. The values of an `if` or a `match` and the elements of an array literal are no places: two dimensions
that are each a number or a size MUST be equal there, else the source MUST be refused with
[`E2001`](./errors.md#e2001-type-mismatch); when a dimension is known only at run time in one of the values, it is so in
the whole. The values of an `if` or a `match` inside such a value, an `else if` too, count as values of the outer one.
When the program runs, the values are not compared with each other, and the place that takes the whole compares as every
place does.

**Expansion.** A dotted operator and the batch dimensions of `matmul` decide at check time which dimension expands. A
dimension that is known only at run time is never taken as 1, also when its value is 1. So `t .+ t` on `let t = x[1:];`
expands no operand and is refused with [`E3016`](./errors.md#e3016-dotted-operator-with-no-expansion); the program
writes `t + t`.

**Extent.** A rule that refuses a program where the type gives an extent, as for the
[index bounds](./ir.md#index-bounds) and the [empty axes](./ir.md#empty-axes), needs a number. For a size and for a
dimension known only at run time the program checks the value when it runs: `x[5]` and `mean(x)` on the shape `[N]` are
valid, and they make the defined stop where `N` is below 6 or is 0.

**Reshape.** An entry that is negative is the first fault of a `reshape`, with
[`E3006`](./errors.md#e3006-negative-dimension). The two counts of elements of a `reshape` are products of dimensions. A
product with the factor 0 is the number 0. Two products of the same numbers and sizes, in any order, are equal, and two
different counts that are numbers MUST be refused with [`E3007`](./errors.md#e3007-element-count-mismatch). Every other
pair is compared when the `reshape` runs, as for `reshape(x, [N, 8])` on the shape `[M]`. A marker `-1` cannot be
computed when another entry is 0 or when the division has a rest: the source MUST be refused with `E3007` when that
entry is the number 0 or when all numbers of the division are known at check time. A difference and such a marker that
show only at run time make the defined stop, whose diagnostic names `E3007`.

## The tensor type

`Tensor` is a predeclared generic type name. Its argument list holds a dtype and a shape, and both are required:
`Tensor<f32, [2, 3]>` is the type of a tensor of `f32` elements with the shape `[2, 3]`. The grammar has no rule of its
own for the tensor type: `IdentifierType` of [`grammar-syntax.ebnf`](./grammar-syntax.ebnf) takes the type arguments,
and a `TypeArgument` is a type or a `Shape`.

- **Dtype.** The dtype MUST be a dtype of the profile; in Core v1 the dtypes are `i32`, `i64`, `f32` and `f64`. Another
  type MUST be refused at check time with [`E2005`](./errors.md#e2005-invalid-dtype-for-operation), and the message
  names the set: `Tensor<bool, [2]>` is refused. An implementation MAY provide more dtypes as an extension and MUST
  document each of them. The reference implementation provides `q16`, the fixed-point type Q16.16: `Tensor<q16, [2]>`.
  An implementation that does not provide it MUST refuse this type with `E2005` too, unless the program declares the
  name: `type q16 = f32;` is valid there, an alias like each other. Every other name that is no type,
  such as `f16`, is refused with [`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner).
- **Both arguments.** `Tensor<f32>` (no shape) MUST be refused at check time with
  [`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner). `tensor<f32[2]>` is not a type, also behind `diff`:
  the message of [`E1105`](./errors.md#e1105-form-that-mind-writes-another-way) gives `Tensor<f32, [2]>`.
- **Dimensions.** A dimension is an integer literal or an identifier (`Dimension`), with no arithmetic: `[N + M]` has
  no derivation. An identifier MUST name a `const` of the type `i64` in scope or a
  [size of the function](#sizes-of-a-function); another name MUST be refused at check time with
  [`E3013`](./errors.md#e3013-unknown-dimension-name). `?` is not a dimension and MUST be refused with
  [`E1105`](./errors.md#e1105-form-that-mind-writes-another-way). A negative dimension is refused with
  [`E3006`](./errors.md#e3006-negative-dimension).
- **Size.** Each dimension, the count of elements of the shape (the product of its dimensions) and the size of the
  tensor in bytes MUST be at most 2^63 - 1. A larger one MUST be refused with
  [`E3012`](./errors.md#e3012-shape-too-large) when the shape is known at check time; a shape that is known only at run
  time makes the [defined stop](./memory.md#the-defined-stop) with [`E6004`](./errors.md#e6004-allocation-failure).
- **Rank 0.** `Tensor<D, []>` is the type `D`: a rank-0 tensor and a scalar of the dtype `D` are one type.

```mind
const N: i64 = 3;

fn scale(x: Tensor<f32, [N]>, k: f32) -> Tensor<f32, [N]> {
    return x * k;
}

fn first(t: Tensor<f32, []>) -> f32 {
    return t;
}
```

The parameter `x` has the shape `[3]`; `k` is a scalar and extends to that shape
([Elementwise binary](#elementwise-binary)); `t` has the type `f32`.

## Sizes of a function

A function that takes tensors of every size declares each size in square brackets behind its name (`SizeParameters` of
[`grammar-syntax.ebnf`](./grammar-syntax.ebnf)). Square brackets hold sizes, in the head of a function and in a type;
angle brackets hold types. A list of sizes in `<` `>`, as in `fn scale<N>(x: Tensor<f64, [N]>)`, and a list of sizes of
a function in a `trait`, in an `impl` block or in an `extern` block MUST be refused with
[`E1101`](./errors.md#e1101-unexpected-token). Where an implementation provides type parameters of a function as an
extension, the sizes stand behind them, as in `fn f<T>[N](x: Tensor<T, [N]>)`; a type parameter is not a size, so
`fn scale<N>(x: Tensor<f64, [N]>)` MUST be refused there with [`E3013`](./errors.md#e3013-unknown-dimension-name).

```mind
fn scale[N](x: Tensor<f64, [N]>, k: f64) -> Tensor<f64, [N]> {
    return x * k;
}

fn mean_of[N](x: Tensor<f64, [N]>) -> f64 {
    return sum(x) / (N as f64);
}

fn main() -> i64 {
    let a: Tensor<f64, [3]> = [1.0, 2.0, 3.0];
    let b: Tensor<f64, [4]> = [1.0, 2.0, 3.0, 4.0];
    let p = mean_of(scale(a, 2.0));
    let q = mean_of(scale(b, 2.0));
    if p == 4.0 && q == 5.0 {
        return 0;
    }
    return 1;
}
```

In the first call of `mean_of`, `N` is 3: `scale(a, 2.0)` is `[2.0, 4.0, 6.0]`, its sum is `12.0`, and `p` is `4.0`.
In the second, `N` is 4: `scale(b, 2.0)` is `[2.0, 4.0, 6.0, 8.0]`, its sum is `20.0`, and `q` is `5.0`. The program
returns 0.

- **Kind.** A size is a value of the type `i64` that never changes: `N = 5;` MUST be refused at check time with
  [`E2402`](./errors.md#e2402-invalid-target-of-a-change). In the body it stands as a value (`N as f64`,
  `while i < N { }`) and as a dimension (`let t: Tensor<f64, [N]> = x;`, `zeros([N])`, `reshape(x, [N, 8])`). It is not
  a constant expression: it is no length of an array type (`[i64; N]` is refused with
  [`E2001`](./errors.md#e2001-type-mismatch)), and the slice
  `x[0:N]` MUST be refused with [`E3018`](./errors.md#e3018-slice-bound-or-stride-that-is-not-constant).
- **Names.** A size MUST NOT have the name of a `const` of the module, of a parameter of the function, of another size
  of the list or of a binding in the body; the second declaration of the name MUST be refused at check time with
  [`E2720`](./errors.md#e2720-duplicate-name). So a size is never hidden.
  A size with the name of an import qualifier or of a module block MUST be refused with
  [`E2730`](./errors.md#e2730-binding-that-hides-a-module-name). A closure takes a size as its capture, and this is no
  second declaration: in `let g = |N; i: i64| -> i64 { i + N };` the captured `N` is still the size, as a value and as a
  dimension, also in the type of the parameter and of the result. A size that is not the capture MUST be refused with
  [`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner) in every place of the closure, a type too.
- **Value.** The value of a size comes from the tensors of the call. The parameters of a tensor type, and those of a
  tuple type with a tensor in it, at any depth of tuples, are read from left to right, and each shape from left to
  right; the first dimension that names the size gives the value. A parameter of another type gives no value, also when
  it can hold a tensor: an `Option` or a `Vec`, as a parameter or in a tuple, can be empty. A size that no parameter
  gives a value MUST be refused at its declaration with [`E3019`](./errors.md#e3019-size-with-no-value):
  `fn linspace[N](a: f64, b: f64) -> Tensor<f64, [N]>` is refused, and with one more parameter `like: Tensor<f64, [N]>`
  it is valid. An argument of another rank than its parameter MUST be refused with
  [`E2001`](./errors.md#e2001-type-mismatch), and a [tensor literal](#tensor-literals) of another depth with
  [`E3010`](./errors.md#e3010-invalid-shape-in-literal).
- **Comparison.** Every other dimension that names the size is compared with the value. Two different numbers, two
  different sizes of the calling function, and a size and a number MUST be refused at check time with
  [`E3003`](./errors.md#e3003-dimension-mismatch). When one of the two is
  [known only at run time](#dimensions-known-only-at-run-time), the program compares them before the first step of the
  body, and a difference makes the [defined stop](./memory.md#the-defined-stop) with the exit status 77, whose
  diagnostic names `E3003`. A dimension inside an `Option` or a `Vec` is always compared at that time, also when both
  are numbers, and only when a tensor is there. An argument whose size is known only at run time is valid:
  `mean_of(zeros([n], f64))` with a parameter `n` reads `N` from the tensor.
- **Calls.** A call never writes a size: `scale[3](a, 2.0)` and `scale::<3>(a, 2.0)` have no derivation and MUST be
  refused with `E1101`. In a call and in a body `name[N]` is an index. In the type of a call, the first number or
  size that the arguments have there stands for the size, where only a dimension that can give the value counts, and
  none inside an `Option` or a `Vec`: `scale(a, 2.0)` has the type `Tensor<f64, [3]>`. When each of these dimensions is
  known only at run time, so is the one of the call.
- **Shapes in the body.** A body is checked once, for all values of its sizes, and the shapes in it are decided at check
  time by name: two dimensions are equal when they are one number or one size. So `p .+ q` MUST be refused with
  [`E3001`](./errors.md#e3001-broadcasting-failure) on the shapes `[N]` and `[M]`, and with
  [`E3016`](./errors.md#e3016-dotted-operator-with-no-expansion) on two tensors of the shape `[N]`; on the shapes
  `[N, 1]` and `[1, M]` it is valid and has the shape `[N, M]`. A function that needs
  two equal sizes writes one name for both. Every other rule that needs two equal dimensions refuses two different
  sizes, and a size and a number, with its own code:
  - `p + q`, `p == q` and `max(p, q)` on the shapes `[N]` and `[M]`, or `[N]` and `[3]`, with
    [`E3015`](./errors.md#e3015-plain-operator-on-two-shapes);
  - `matmul`, `dot`, `conv2d`, `concat` and `stack` with [`E3003`](./errors.md#e3003-dimension-mismatch), and so a call
    `same(p, q)` of a function whose two parameters have the shape `[N]`;
  - an argument `[N]` for a parameter `[3]`, and a result `[M]` where the function gives `[N]`, with
    [`E2001`](./errors.md#e2001-type-mismatch);
  - `squeeze(x, [0])` on the shape `[N]` with [`E3009`](./errors.md#e3009-squeeze-dimension-not-1); `squeeze(x)`
    removes the dimensions that are the number 1 and keeps a size.
- **One body.** The module holds one body of the function for all values of its sizes, and the body reads each size from
  its tensor at entry. The comparison and the stop are instructions of the module, so the hash of the module covers
  them; this edition does not name them in [Core IR](./ir.md) yet ([Compile-time evidence
  chain](./model-artifact.md#compile-time-evidence-chain-rfc-0016)). An implementation MAY make a copy of the body for
  one value as an optimization. The copy MUST give the same result, and the evidence MUST NOT name it.

```mind
fn project[M, K](w: Tensor<f64, [M, K]>, x: Tensor<f64, [K]>) -> Tensor<f64, [M]> {
    return sum(w .* x, [1], false);
}
```

With a `w` of the shape `[2, 3]` and an `x` of the shape `[3]`, `M` is 2, `K` is 3 and the result has the shape `[2]`.
With an `x` of the shape `[4]` the value 3 of `K` from `w` differs from the 4 of `x`, and the call is refused with
`E3003`.

## Tensor literals

An array literal whose expected type is `Tensor<D, S>` is a tensor literal, also when it is a repeat form `[v; n]`.
Its nesting depth is the rank, and the lengths of its nested lists are the dimensions; those of a repeat form are `n`
and the dimensions of the row `v`, also when `n` is 0. They MUST equal the shape `S`, else the literal MUST be refused
at check time with [`E3010`](./errors.md#e3010-invalid-shape-in-literal). The type of a tensor parameter of a library
function, such as the `Tensor<T>` of `sum`, writes no shape and is no such expected type: an array literal as its
argument MUST be refused at check time with [`E2001`](./errors.md#e2001-type-mismatch), as in `sum([1, 2])`, and
`sum(tensor([1, 2]))` is 3. A parameter of the type `T` that another argument decides gives the literal a type: beside
a tensor `t` of the type `Tensor<i64, [2]>`, `max([1, 2], t)` is valid ([Type of a
literal](./types.md#type-of-a-literal)) and `max([1, 2, 3], t)` is `E3010`. An array literal as the second argument of
`max` or `min` is always the list of axes ([Basic arithmetic](./stdlib.md#basic-arithmetic)). As an argument of a
function of the program, a literal gives a [size of the called function](#sizes-of-a-function) its value or is
compared with it, with [`E3003`](./errors.md#e3003-dimension-mismatch) for a difference, as every other tensor is:
`mean_of([1.0, 2.0, 3.0])` is valid, and `N` is 3. A ragged literal, whose nested lists at one depth have different
lengths, MUST be refused with `E3010` as well. A cast of a value of another type to a tensor type, written with a type
name (`e as V` after `type V = Tensor<f32, [2]>;`), MUST be refused with [`E2016`](./errors.md#e2016-invalid-cast),
and a cast of a tensor to its own type is the identity; the type of a cast has no type-argument list, so
`e as Tensor<f32, [2]>` has no derivation ([Casts](./language.md#casts)). The tensor constructor `tensor(e, dtype: D)`
([Tensor operations](./language.md#tensor-operations)) converts the dtype.

```mind
let m: Tensor<f32, [2, 3]> = [[1.0, 2.0, 3.0],
                              [4.0, 5.0, 6.0]];
```

`let t: Tensor<f32, [2]> = [1.0, 2.0, 3.0];` (three elements for the dimension 2) and
`let r: Tensor<f32, [2, 2]> = [[1.0], [2.0, 3.0]];` (a ragged literal) are refused with `E3010`.

## Indexing a tensor

An index of a tensor holds one item for each leading axis, separated by `,` (`IndexOperator` and `IndexItem` of
[`grammar-syntax.ebnf`](./grammar-syntax.ebnf)): `t[i, j]`. It holds at most rank items; a source with more MUST be
refused at check time with [`E3014`](./errors.md#e3014-too-many-index-items). The axes after the last item are taken
whole. An item that is a scalar index drops its axis, and an item that is a slice (`s:e:k` and its forms with omitted
parts, [Tuple index](./language.md#tuple-index)) keeps it. An index of an array `[T; n]` or of a `Vec<T>` holds one
item: `v[0, 1]` on a `Vec<i64>` is refused with `E3014` too.

The start, the stop and the step that a slice writes MUST be constant expressions, as the initializer of a `const` is
([Module level](./language.md#module-level)), because they give a dimension of the type of the result: `t[0:i]` with a
parameter `i` is refused at check time with [`E3018`](./errors.md#e3018-slice-bound-or-stride-that-is-not-constant), and
`t[::-1]`, whose step is not positive, with [`E3017`](./errors.md#e3017-slice-step-or-stride)
([Tuple index](./language.md#tuple-index)). The lists of the function `slice` and the strides of `conv2d`
follow the same rules.

```mind
fn pick(t: Tensor<f32, [4, 3]>) -> Tensor<f32, [4]> {
    return t[:, 1];
}
```

`t[2]` has the shape `[3]`, `t[2, 1]` is an `f32`, `t[:, 1]` has the shape `[4]` and `t[1:3, :]` has the shape
`[2, 3]`. `t[0, 1, 2]` on this rank-2 tensor is refused with `E3014`.

**A tensor is a value.** Binding, assigning, passing or returning a tensor copies its elements, as for a fixed array
([Record identity and fixed-array values](./types.md#record-identity-and-fixed-array-values)).

**A store into a tensor** ([Bindings and assignment](./language.md#bindings-and-assignment)) names one element of a
tensor of rank 1, with one scalar index, and changes the tensor of the place and no copy of it: after
`let mut v = tensor([1, 2]);`, `v[0] = 9;` changes that one element of `v`. A store into one element of a tensor of rank
2 or more is not part of the language in release 0.10 and MUST be refused at check time with
[`E2402`](./errors.md#e2402-invalid-target-of-a-change); the form comes with a later release. After
`let mut t = tensor([[1, 2], [3, 4]]);`, this refuses `t[0][1] = 9;`, `t[0][1] += 9;` and `t[1, 0] = 9;`. A store into a
row or a slice is not part of the language in release 0.10 either: `t[0] = u;`, `t[0] += u;`, `t[:, 1] = u;` and
`v[0:1] = w;` MUST be refused at check time with `E2402`.

## Comparison of tensors

`==` and `!=` on two tensors of one dtype and one shape compare the whole values and give one `bool`; there is no
broadcast. Two dtypes MUST be refused at check time with
[`E2004`](./errors.md#e2004-dtype-mismatch-in-binary-operation), and two shapes with
[`E3015`](./errors.md#e3015-plain-operator-on-two-shapes). `<`, `<=`, `>` and `>=` with a tensor operand MUST be
refused at check time with [`E2008`](./errors.md#e2008-operator-not-defined-for-tensor-operands).

## Broadcasting

Broadcasting is the rule by which the dotted operators `.+`, `.-`, `.*`, `./` and `.%` and the batch dimensions of
`matmul` extend the shapes of two operands to one shape ([Elementwise binary](#elementwise-binary)). The plain
operators and the elementwise functions of two operands do not broadcast. The rule aligns the two shapes from the
right and extends a dimension of size 1.

Given two shapes `A` and `B`, broadcasting proceeds as:

1. Align shapes from the **right** by inserting leading dimensions of size `1`
   to the shorter shape as needed.
2. For each dimension (from right to left):
   - if the extents are equal (`a_i == b_i`), the result extent is that value;
   - if one of the extents is `1`, the result extent is the other value;
   - otherwise broadcasting fails.

Formally, let `A'` and `B'` be the aligned shapes of the same rank `k`. Then
for each i ∈ {0, ..., k-1}:

```text
if A'[i] == B'[i]      → C[i] = A'[i]
else if A'[i] == 1     → C[i] = B'[i]
else if B'[i] == 1     → C[i] = A'[i]
else                   → error (incompatible shapes)
```

The broadcasted shape `C` is the dimension-by-dimension result of this rule.
If any dimension fails the compatibility checks, the operator is required to
produce a **shape error** rather than silently proceeding.

### Formal broadcasting algorithm

The following algorithm defines broadcasting semantically and MUST be followed by all conforming implementations:

```
Algorithm: Broadcast(ShapeA, ShapeB) → ShapeC or Error

Inputs:
  ShapeA = [a₀, a₁, ..., aₘ₋₁]  // Shape with rank m
  ShapeB = [b₀, b₁, ..., bₙ₋₁]  // Shape with rank n

Output:
  ShapeC = [c₀, c₁, ..., cₖ₋₁]  // Broadcasted shape with rank k
  or BroadcastError             // Incompatible shapes

Procedure:
  1. Determine target rank:
       k ← max(m, n)

  2. Align shapes from the right (prepend 1s to shorter shape):
       If m < k:
         ShapeA' ← [1, 1, ..., 1 (k-m times), a₀, a₁, ..., aₘ₋₁]
       Else:
         ShapeA' ← ShapeA

       If n < k:
         ShapeB' ← [1, 1, ..., 1 (k-n times), b₀, b₁, ..., bₙ₋₁]
       Else:
         ShapeB' ← ShapeB

  3. Compute broadcasted dimensions:
       For i from 0 to k-1:
         aᵢ' ← ShapeA'[i]
         bᵢ' ← ShapeB'[i]

         If aᵢ' == bᵢ':
           cᵢ ← aᵢ'
         Else if aᵢ' == 1:
           cᵢ ← bᵢ'
         Else if bᵢ' == 1:
           cᵢ ← aᵢ'
         Else:
           Return BroadcastError(
             message: "Incompatible shapes for broadcasting",
             dimension: i,
             extent_a: aᵢ',
             extent_b: bᵢ'
           )

  4. Return ShapeC ← [c₀, c₁, ..., cₖ₋₁]
```

### Broadcasting examples

Implementations MUST produce the following results:

**Example 1: Scalar broadcast**
```
A = []        (rank-0 scalar)
B = [3, 4, 5]
Result = [3, 4, 5]

Aligned: A' = [1, 1, 1], B' = [3, 4, 5]
Broadcast: [1→3, 1→4, 1→5] = [3, 4, 5]
```

**Example 2: Leading dimension broadcast**
```
A = [1, 5]
B = [3, 5]
Result = [3, 5]

Aligned: A' = [1, 5], B' = [3, 5]
Broadcast: [1→3, 5] = [3, 5]
```

**Example 3: Multi-dimensional broadcast**
```
A = [3, 1, 5]
B = [1, 4, 5]
Result = [3, 4, 5]

Aligned: A' = [3, 1, 5], B' = [1, 4, 5]
Broadcast: [1→3, 1→4, 5] = [3, 4, 5]
```

**Example 4: Broadcast error (incompatible)**
```
A = [3, 4]
B = [3, 5]
Result = BroadcastError

Aligned: A' = [3, 4], B' = [3, 5]
Dimension 1: 4 ≠ 5 and neither is 1 → Error
```

**Example 5: Rank mismatch with broadcast**
```
A = [5]
B = [3, 4, 5]
Result = [3, 4, 5]

Aligned: A' = [1, 1, 5], B' = [3, 4, 5]
Broadcast: [1→3, 1→4, 5] = [3, 4, 5]
```

### Broadcasting invariants

Conforming implementations MUST maintain these invariants:

1. **Commutativity**: `Broadcast(A, B) = Broadcast(B, A)` for all compatible shapes
2. **Associativity**: `Broadcast(Broadcast(A, B), C) = Broadcast(A, Broadcast(B, C))` when defined
3. **Identity with rank-0**: `Broadcast(A, []) = A` for any shape A
4. **Identity with ones**: `Broadcast(A, [1, 1, ..., 1]) = A` when ranks match
5. **Determinism**: Same input shapes MUST always produce the same output or error
6. **Error precision**: Broadcast errors MUST identify the failing dimension index

### Elementwise unary

For **unary elementwise** operators (the prefix operator `-` and, for example,
`relu`, `exp`, `log`) no broadcasting is required. The output shape is
exactly the input shape:

```text
Shape_out = Shape_in
```

An operand of a dtype outside the domain of the operator (for example, an
integer tensor for a floating-point-only operator) MUST be refused at check time
with [`E2005`](./errors.md#e2005-invalid-dtype-for-operation).

### Elementwise binary

A binary elementwise operation has two source forms, and the form says whether the shapes broadcast
([Tensor operators and broadcasting](./language.md#tensor-operators-and-broadcasting)):

- **Plain operators** `+`, `-`, `*`, `/` and `%`, and the elementwise functions of two operands such as `max(a, b)`,
  need one dtype and one shape on two tensors; the output has that shape. A scalar operand extends to the shape of the
  tensor operand. A plain operator or such a function on two tensors of different shapes MUST be refused at check time
  with [`E3015`](./errors.md#e3015-plain-operator-on-two-shapes); where the two shapes broadcast together, the fix of
  the operator is the dotted operator. A dimension that is known only at run time is compared when the
  operator or the function runs ([Dimensions known only at run time](#dimensions-known-only-at-run-time)).
- **Dotted operators** `.+`, `.-`, `.*`, `./` and `.%` broadcast. The operands share a dtype, and the output shape is
  the broadcasted shape of the two inputs:

  ```text
  Shape_out = Broadcast(Shape_lhs, Shape_rhs)
  ```

  If broadcasting fails (as defined above), the source MUST be refused with
  [`E3001`](./errors.md#e3001-broadcasting-failure). A dotted operator on two numbers or tensors that expands no
  operand (two tensors of one shape, a scalar operand, or two scalars) MUST be refused at check time with
  [`E3016`](./errors.md#e3016-dotted-operator-with-no-expansion), and the fix is the plain operator. A dotted operator
  has the precedence of its plain operator.

Two operands of different dtypes MUST be refused with
[`E2004`](./errors.md#e2004-dtype-mismatch-in-binary-operation) in both forms. On the shapes `[2]` and `[3]`,
`a + b` is refused with `E3015` and `a .+ b` with `E3001`. When more than one code fits one operator expression, the
[order of the catalog](./errors.md#order-of-codes-in-an-operator-expression) holds. So every expansion of a shape is
written in the source, and one search for the dotted operators finds every one.

```mind
fn outer_sum(col: Tensor<f32, [3, 1]>, row: Tensor<f32, [1, 4]>) -> Tensor<f32, [3, 4]> {
    return col .+ row;
}

fn add(a: Tensor<f32, [3, 4]>, b: Tensor<f32, [3, 4]>) -> Tensor<f32, [3, 4]> {
    return a + b;
}
```

`col + row` (a plain operator on the shapes `[3, 1]` and `[1, 4]`) is refused with `E3015`, and the fix is
`col .+ row`. `a .+ b` on two tensors of the shape `[3, 4]`, `t .* 2.0` and `a .+ b` on two `i64` scalars are refused
with `E3016`, and the fix is the plain operator. The IR operations of both forms are the operations of
[Core IR](./ir.md#binary-operations); the Core v1 conformance suite holds rows for both forms and for a failing
broadcast.

## Reductions

Core v1 defines two forms of reduction:

- **full reductions** that reduce all axes to a scalar (rank-0);
- **axis-aware reductions** that reduce along specified axes, preserving the
  remaining dimensions.

Both forms are part of Core v1. The `Sum` and `Mean` instructions support both
modes via the `axes` and `keepdims` parameters (see `ir.md` for the full
instruction specification and `conformance.md` for required test coverage).

### Full reductions

A full reduction (`axes = []`, i.e. empty axes list) reduces all dimensions:

```text
Input:  Tensor<f32, [d_0, d_1, ..., d_{n-1}]>
Output: Tensor<f32, []>    (rank-0 scalar, the type f32)
```

If the input is already a scalar (`[]`), the output is also a scalar of the
same shape. Implementations must not silently change the rank (for example, to
`[1]`); the scalar representation is part of the contract.

### Axis-aware reductions

Axis-parameterized reductions (for example, `Sum(input, axes=[1], keepdims=false)`)
reduce along the specified axes:

- If `keepdims = false`: the reduced axes are removed from the output shape.
  Example: `Sum([3, 4, 5], axes=[1], keepdims=false)` produces shape `[3, 5]`.
- If `keepdims = true`: the reduced axes are replaced with size `1`.
  Example: `Sum([3, 4, 5], axes=[1], keepdims=true)` produces shape `[3, 1, 5]`.

The following error model applies to axis-aware reductions:

- invalid or out-of-range axes must produce a shape error;
- duplicate axis indices must produce a shape error;
- negative axis indices are supported and normalized via `axis = axis + rank`
  when `axis < 0`.

## Matrix multiplication

Core v1 defines a canonical **matrix multiplication** shape rule for
`matmul`:

- inputs must be **rank-2 or greater** tensors;
- the trailing two dimensions participate in the matrix multiply;
- the inner dimensions must match.

Formally:

```text
A: Tensor<T, [M, K]>
B: Tensor<T, [K, N]>
----------------------------
matmul(A, B): Tensor<T, [M, N]>
```

If either input has rank smaller than 2, or if `K` does not match between the
inputs, the operator must produce a shape error.

The source form of the matrix product is the call `matmul(a, b)`. The token `@` has no production: `a @ b` MUST be
refused with [`E1105`](./errors.md#e1105-form-that-mind-writes-another-way), and the message gives `matmul(a, b)`
([Tokens](./lexical.md#tokens)).

For tensors with **batch dimensions**, leading dimensions follow the
broadcasting rules described earlier. The resulting shape is therefore:
`Broadcast(batch_lhs, batch_rhs) ++ [M, N]`.

## Relationship to dtypes

This chapter focuses on shapes. Dtype rules (for example, which element types
are accepted by each operator) are specified alongside the operator registry
and runtime semantics. Implementations must ensure that shape and dtype checks
are consistent:

- an operator may reject an input for dtype reasons even when shapes are
  compatible;
- the resulting error must still be deterministic and follow the general error
  model.

## Reference shape engine

The Core v1 shape rules in this chapter are intended to be straightforward to
implement. The reference implementation in `star-ga/mind` exposes a small shape
engine (`mind::shapes::engine`) that:

- encodes the high-level rule category for each Core v1 operator
  (unary/binary elementwise, full reduction, 2D matmul);
- implements broadcasting as defined above; and
- provides helpers to infer output shapes or report structured shape errors.

Other implementations are not required to use this engine, but they are
expected to produce the same outcomes (shapes or shape errors) for the same
operator and input shapes when claiming Core v1 conformance.

## Device independence

Core v1 defines:

- a CPU baseline which provides a stable, device-agnostic Core v1 execution
  environment; and
- a GPU profile that extends the CPU baseline with device/backend semantics.

Shape and dtype semantics are **device-agnostic**: a conforming implementation
MUST apply the same rules regardless of the chosen device kind.
