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

# Surface Language (Normative)

This chapter summarises the Core v1 surface language constructs that compile down to the Core IR.
Detailed lexical and type rules continue to live in the chapters ([`lexical.md`](./lexical.md),
[`types.md`](./types.md)); this document consolidates the tensor-oriented subset implemented in
[`star-ga/mind`](https://github.com/star-ga/mind).

## Syntax overview

- **Modules and items**: a module holds items only: functions, type declarations, structs, enums, constants,
  traits, impl blocks, imports and extern blocks ([Items and modules](#items-and-modules)). Functions
  declare named parameters and a result type and compile to IR module inputs and outputs.
- **Statements**: `let`, assignment, expression statements, `return`, loop exits, `assert` and the
  block-like forms ([Bindings and assignment](#bindings-and-assignment), [Block-like statements](#block-like-statements),
  [Statement separators](#statement-separators)).
- **Expressions**: literals, the unary operators `-`, `!` and `~`, the binary operators of
  [the precedence table](#operator-precedence-and-associativity), casts, calls, method calls, index, slice and tuple
  index, record literals, `if`, `match`, the loops and the tensor constructor.
- **Tensor literals**: may appear with explicit dtype annotations. Rank-0 literals represent scalars.
- **Control flow**: `if`, `match`, `while`, `for`, `loop`, `break`, `continue` and `return` are forms of the surface
  language. They are lowered before the [Core IR](./ir.md), which holds straight-line tensor programs.

## Operator precedence and associativity

This table is the one precedence table of the specification; the comment of `Expression` in
[`grammar-syntax.ebnf`](./grammar-syntax.ebnf) points to it, and the rules of that grammar derive it. The forms are
listed from the one that binds tightest to the one that binds loosest.

| Level | Operators | Description | Associativity | Example |
|-------|-----------|-------------|---------------|---------|
| **1 (highest)** | `[]` `.f` `.N` `.m(...)`, and `(...)` after a name | Index and slice, field access, tuple index, method call, call | Left to right | `a[i]`, `p.x`, `t.0`, `o.unwrap_or(0)`, `f(x)` |
| **2** | Unary `-` `!` `~` | Negation, logical not, bitwise complement | Right to left | `-x`, `!flag`, `~m` |
| **3** | `as` | Cast (`CastExpression`); the right operand is a type | Left to right | `a * b as f64` is `a * (b as f64)` |
| **4** | `*` `/` `%` `.*` `./` `.%` | Multiplication, division, remainder; the dotted forms broadcast | Left to right | `a * b`, `a % n`, `t .* u` |
| **5** | `+` `-` `.+` `.-` | Addition, subtraction; the dotted forms broadcast | Left to right | `a + b - c`, `t .+ u` |
| **beside 4 and 5** | `&` `\|` `^` `<<` `>>` | Bit operators ([rules](#bitwise-and-shift-operators)) | `&`, `\|` and `^` chain only with themselves; `<<` and `>>` do not chain | `x & mask`, `(a << 2) + 1` |
| **6** | `==` `!=` `<` `>` `<=` `>=` | Comparison | None: no chain | `a == b`, `x < y` |
| **7** | `&&` | Logical and | Left to right | `a && b` |
| **8 (lowest)** | `\|\|` | Logical or | Left to right | `a \|\| b` |

Assignment is not an operator: `p = e;` and `p op= e;` are statements and have no value
([Bindings and assignment](#bindings-and-assignment)). The comma separates the elements of a list and the arguments of
a call; it is not an operator.

A cast `e as T` binds tighter than `*`, `/` and `%` and looser than a unary operator: `a * b as f64` is
`a * (b as f64)`, `-x as f64` is `(-x) as f64`, and `x as i64 as f64` is `(x as i64) as f64`. The type of
`e as T` is `T`. [Casts](#casts) gives the casts that are allowed and their values.

### Precedence rules

1. **Higher precedence binds tighter**: `a + b * c` parses as `a + (b * c)`, not `(a + b) * c`.
2. **Same precedence uses associativity**: `a - b + c` parses as `(a - b) + c` (left to right).
3. **Parentheses override precedence**: `(a + b) * c` forces addition before multiplication.
4. **Postfix forms bind tightest**: `f(x) + g(y)` calls the functions before the addition, and `-5.abs()` is
   `-(5.abs())`, because a unary operator applies to the whole postfix expression.
5. **Bit operators do not mix without parentheses.** An operand of a bit operator is a cast expression or a tighter
   form. `&`, `|` and `^` chain only with the same operator (`a & b & c`), and `<<` and `>>` take two operands and do
   not chain. A bit operator beside another bit operator, or beside `+`, `-`, `*`, `/`, `%` or a dotted operator,
   without parentheses has no derivation and MUST be refused with `E1106`; the message gives both parenthesised
   forms. So `0 - 17 >> 2`, `a + b & c`, `x & y | z`, `1 | 2 << 1 ^ 7` and `a << 1 << 2` are refused, and
   `(0 - 17) >> 2` and `0 - (17 >> 2)` are valid. A bit expression is an operand of a comparison: `x & 3 == 2` is
   `(x & 3) == 2`.
6. **Comparison is not associative.** A comparison operator never has a comparison as its direct operand:
   `a < b < c` and `a == b == c` have no derivation and MUST be refused with `E1101`; the message gives the form
   `a < b && b < c`. With parentheses a comparison is an operand: `(a < b) == c` is derived.

### Examples

**Example 1: Arithmetic precedence**
```mind
let result = a + b * c - d;
// Parses as: a + (b * c) - d
// Then: (a + (b * c)) - d
```

**Example 2: Unary operators**
```mind
let neg_sum = -a + b;
// Parses as: (-a) + b

let double_neg = - -x;
// Parses as: -(- x)
```

**Example 3: Comparison and logical**
```mind
let cond = x < y && a == b;
// Parses as: (x < y) && (a == b)

let complex = a + b > c * d || flag;
// Parses as: ((a + b) > (c * d)) || flag
```

**Example 4: Assignment and compound assignment**
```mind
let mut x = 0;
let z = 1;
x = z;
// A statement: it stores the value of z in x and has no value

let mut a = 1;
let b = 2;
let c = 3;
a += b * c;
// A statement: a = a + (b * c), with the place a evaluated once
```

A chain `x = y = z;` and an assignment inside an expression, such as `if x = 1 { }`, have no derivation and MUST be
refused with `E1107`; the message names `==` for a comparison.

**Example 5: Function calls and indexing**
```mind
let value = f(x)[0] + g(y).field;
// Parses as: (f(x)[0]) + (g(y).field)
// The left operand is evaluated first: f(x), then the index [0];
// then g(y) and the field access .field; finally the addition +
```

**Example 6: Bit operators**
```mind
let high = (x & 0xF0) >> 4;
let shifted = (a << 2) + 1;
let low_set = x & 3 == 2;
// Parses as: (x & 3) == 2
```

### Tensor operators and broadcasting

A plain arithmetic operator (`+`, `-`, `*`, `/`, `%`) on two tensors needs one dtype and one shape; a scalar operand
extends to the shape of the tensor operand. A plain operator on two tensors of different shapes MUST be refused at
check time with [`E3015`](./errors.md#e3015-plain-operator-on-two-shapes)
([Dimensions known only at run time](./shapes.md#dimensions-known-only-at-run-time) are compared at run time); where the
shapes broadcast together, the fix is the dotted operator. The dotted operators `.+`, `.-`, `.*`, `./` and `.%`
broadcast the shapes of their operands by the [broadcasting rules](./shapes.md#broadcasting); they have the precedence
of their plain operators. A dotted operator on two numbers or tensors MUST be refused at check time with
[`E3016`](./errors.md#e3016-dotted-operator-with-no-expansion) when it expands no operand: on two tensors of one shape,
with a scalar operand, or on two scalars; the fix is the plain operator. Two shapes that do not broadcast together MUST
be refused with [`E3001`](./errors.md#e3001-broadcasting-failure) under a dotted operator. When more than one code fits
one operator expression, the [order of the catalog](./errors.md#order-of-codes-in-an-operator-expression) holds: the
operand kind comes first (`E2001` for `unit`, else `E2005`, as for `t.-1` on a tuple), then the dtype (`E2004`). So
every expansion of a shape is written in the text, and a text with no expansion has one spelling. An elementwise
function of two tensors, such as `max(a, b)`, expands no operand: two shapes MUST be refused with
[`E3015`](./errors.md#e3015-plain-operator-on-two-shapes).

The matrix product is the function `matmul(a, b)` ([Tensor operations](#tensor-operations)); as a call it binds
tighter than every operator: `matmul(A, B) + C` performs the product first. `@` is a reserved token with no production
([Tokens](./lexical.md#tokens)).

**Example: Tensor arithmetic**
```mind
let result = alpha * X + beta * Y;
// Parses as: (alpha * X) + (beta * Y)
// alpha and beta are scalars and extend; X and Y have one dtype and one shape

let grid = col .* row;
// col has the shape [3, 1] and row the shape [1, 4]: the dotted operator broadcasts to [3, 4]
```

### Associativity edge cases

**Left-associative subtraction**:
```mind
let r = a - b - c;  // Parses as (a - b) - c, NOT a - (b - c)
// Important: these are different!
// (5 - 3) - 2 = 0
// 5 - (3 - 2) = 4
```

### Precedence vs type checking

Precedence determines parse tree structure, not type validity:

```mind
let invalid = t + 5;  // Parses correctly as (t + 5)
                      // But may fail type checking if dtypes incompatible
```

Type errors are caught AFTER parsing, during type checking phase.

### Operand and condition types

There is no truth value of a value that is not a `bool`. The condition of `if`, `while` and `assert`, the guard of a
`match` arm, and the operands of `!`, `&&` and `||` MUST have the type `bool`; an expression of another type there MUST
be refused at check time with [`E2001`](./errors.md#e2001-type-mismatch): `if 5 { }`, `!5` and `true && 5` are refused.

The arithmetic operators (`+`, `-`, `*`, `/`, `%` and the dotted operators) take numbers and tensors; an operand of
the type `bool`, a tuple type, a struct type or an enum type MUST be refused at check time with
[`E2005`](./errors.md#e2005-invalid-dtype-for-operation) (`true + 1`, `E::A + 1`).

`==` and `!=` compare two values of one type, and `a != b` is `!(a == b)`:

- Numbers, `bool` and strings compare by value, a string by its bytes, and an `enum` with no payload in any variant
  compares by its variant. Two tensors compare as [Comparison of tensors](./shapes.md#comparison-of-tensors) says.
- The predeclared compound types compare by their parts: two tuples or two arrays element by element from index 0, up
  to the first two elements that differ, and two values of `Option` or `Result` first by the variant and then by the
  payload. The comparison reads no part behind that place: with two tensors whose lengths are known only at run time
  and differ, `(1, x) == (2, y)` is false, and `(1, x) == (1, y)` makes the [defined
  stop](./memory.md#the-defined-stop) for the lengths. `(1, 2) == (1, 2)` is true, and `o == Some(4)` is true when `o`
  holds a 4. Each part MUST have `==` itself. Where both operands are made of literals only, neither gives the other a
  type argument, so `None == None` and `Ok(1) == Err("a")` MUST be refused at check time with
  [`E2003`](./errors.md#e2003-cannot-infer-type).
- No other type has `==` in this edition: a struct, an `enum` with a payload in some variant, `Vec`, `Map` and the
  slice types `&[T]` and `&mut [T]` have none. Such a type can hold an address, so equal fields and equal values are
  two things, and no form lets a type say what equal means. An operand of such a type, or of a compound type with such
  a part at any depth, MUST be refused at check time with `E2005` at the operator: `p == q`, `(p, 1) == (q, 1)` and
  `Some(p) == Some(q)` on two structs, and `xs == ys` on two `Vec<i64>`. A `match` or a function does the work, and
  `p.x == q.x` is valid for a number `x`. The type `unit` has no `==` either: with an `r` of the type
  `Result<unit, String>`, `r == Ok(())` is `E2005`; a bare operand of the type `unit`, and a `()` where the other
  operand has another type, is `E2001`, as below.

`<`, `<=`, `>` and `>=` take numbers only; an operand of another type, such as a `bool` or a struct, MUST be refused
with `E2005`, and a tensor with [`E2008`](./errors.md#e2008-operator-not-defined-for-tensor-operands). An operand of
the type `unit` where an operator needs another type MUST be refused with `E2001` ([The unit
value](./types.md#the-unit-value)). Two dtypes under an arithmetic operator and two types under a comparison MUST be
refused with [`E2004`](./errors.md#e2004-dtype-mismatch-in-binary-operation), also when one of two number types holds
every value of the other (`a + b` and `a < b` for an `i32` and an `i64`), and two tensors of two shapes under `==` or
`!=` with [`E3015`](./errors.md#e3015-plain-operator-on-two-shapes). A bare literal gets its type and its code by
[Type of a literal](./types.md#type-of-a-literal): `x + 300` for a `u8` is
[`E2408`](./errors.md#e2408-literal-out-of-range), and `y * 2` for an `f64` is `E2001`.

A prefix `-` takes a number, or a tensor element by element. On an operand of an unsigned integer type it MUST be
refused at check time with `E2005`; `0 - x` writes the wrapping subtraction. An operand of every other type, such as
an `enum`, is `E2005` too, but one of the type `unit` is `E2001`. A prefix operator binds tighter than `as`:
`-E::A as i64` is `(-E::A) as i64` and is refused, and `-(E::A as i64)` is the negative of the number. A `-` before a
literal makes one negative value, so `let a: u8 = -1;` is `E2408`. `~e` is the bitwise complement of an integer `e`
and has its type; `!` takes a `bool` only. The unary operators are `-`, `!` and `~`: there is no unary `+`, and Core
v1 has no references, so `+x` and `&x` have no derivation and MUST be refused with `E1101`.

> **Reference compiler 0.10.9.** The reference differs from the table above in these places: two fixed arrays of numbers (`[T; N]`)
> keep their arithmetic and bit operators, element by element, and `==` and `!=` on them are refused with `E2005`; two
> written units, `() == ()`, are equal in a build (`mindc test` stops at a written `()` in a comparison with a message).
> These build with the warning `value_change`, and release 0.11 refuses them: a `bool` or a value of an `enum` with no
> payload as a number in an operator, an integer as a condition or as an operand of `&&`, `||` or `!`, and `-x` on a
> value of an unsigned type.

### Floating-point comparisons

For `f32` and `f64` operands, `<`, `<=`, `>`, `>=` and `==` are IEEE 754 ordered comparisons: each is
false when either operand is NaN. `!=` is true when either operand is NaN, so `NaN != NaN` is true.
`-0.0 == 0.0` is true (negative zero equals positive zero). Consequently `!(a < b)` and `a >= b`
differ when an operand is NaN. This is a clarification: it restates, for comparisons, the IEEE 754
requirement in the numeric-overflow rule of [Security and Safety](./security.md#tensor-safety) and
adds no operator.

**Implementation status (informative).**

- The reference MLIR path emits `arith.cmpf` with the ordered predicates `olt`, `ole`, `ogt`, `oge`
  and `oeq`. Since compiler `2597ee9c` (v0.10.3) it emits the unordered `une` for `!=`; the
  v0.10.2 release used the ordered `one`, so `NaN != NaN` was false there.
- The native x86-64 backend (`--backend native`) matches this for `f64` since `ccbb00b8` (v0.10.3). The evidence is
  one script gate: 14 operand pairs plus one NaN program, each also built with the MLIR backend, with the pair
  programs checked against Python float comparisons. That gate is run in preflight, not in CI, and covers `f64` on
  x86-64 only. The compiler independence audit records the gate as exiting 1 (its wording: "3 of 5 in-profile programs
  fail"), and the `ccbb00b8` commit message records three helper-intrinsic programs and the tensor first-fence fixture
  as already red before it. No passing run is attached here; that the 15 comparison programs pass is inferred from
  that commit message, which names only those four items as red. The 14 pair programs pass their operands as
  parameters of one function (`fn k(x: f64, y: f64)`); the NaN program compares a local variable with the literal
  `0.0`. The backend's first admission check refuses `f32`, `f16` and `bf16` scalars (`a1b0b5f5`), so `f32`
  comparisons are not available there.
- The reference `mindc test` evaluator had a defect for `f64` comparisons used as `if` or
  `while` conditions or as `match` guards: it treated only an integer 0 as false (compiler
  independence audit, finding 15, `docs/independence-audit-plan-20260925.md` in `star-ga/mind`). With
  release 0.10.9 the comparisons of a NaN and of two ordered values in these three places give the values of this rule.

### Integer arithmetic

The two operands of `+`, `-`, `*`, `/` and `%` on integers have one integer type `T` ([Operand and condition
types](#operand-and-condition-types)), and the result has the type `T` too. `N` is the width of `T` in bits: 8, 16, 32
or 64.

| Row | Expression | Value |
|-----|------------|-------|
| 1 | `a + b`, `a - b`, `a * b` | The low `N` bits of the exact result, in two's complement for a signed `T`. For the `u8` values 200 and 100, `a + b` is 44. |
| 2 | `-a`, `T` signed | The value of `0 - a` by row 1. For the `i8` value -128 it is -128. |
| 3 | `a / b`, `a % b` | The value of [Integer division and remainder](#integer-division-and-remainder). |

These values, and those of [Bitwise and shift operators](#bitwise-and-shift-operators), hold in every place: as an
operand of a larger expression, as an argument, a condition, an index or a bound of a `for`, after `return`, before
`as`, in the initializer of a `const`, and also when an implementation computes the value at check time. So a value is
in the range of its type before it is stored, and a store changes no value. With `a` and `b` as in row 1, `(a + b) / 2`
is 22, `a + b == 44` is true, and `a + 100` is 44.

The type that a place expects does not change the width of an operator whose operand, for a shift the left operand,
has a type of its own: `let x: i64 = a + b;` is 44, because the sum is a `u8` that changes to `i64` afterwards
([Implicit change of a number type](./types.md#implicit-change-of-a-number-type)). A cast names another width: `a as i64 + b as i64` is 300, and
`(a + b) as i64` is 44. A compound assignment follows the same rules: after `let mut c = a;`, `c += b;` gives 44, and
`c += n;` with an `i64` `n` is refused with `E2004`.

An integer step `+`, `-`, `*`, `/` or unary `-` of an expression made of literals only whose value is outside the range
of its type does not wrap: `let x: u8 = 200 + 100;` is refused at check time
([Type of a literal](./types.md#type-of-a-literal)). The name of a `const` and a cast are no literals: with
`const K: u8 = 200;`, `K + K` is 144, and `200 as u8 + 100 as u8` is 44.

An operator on tensors of an integer dtype gives these values for each element, and the integer reductions wrap at the
width of the dtype ([Reductions](./ir.md#reductions)).

> **Reference compiler 0.10.9.** An integer of 8, 16 or 32 bits has the width of its type in a calculation, also
> behind a `let`, a field, an element, a payload or a call result, and `mindc check` names each such calculation that
> goes into 64 bits with the warning `value_change`. The reference does not yet follow this section in these places:
>
> - Two integer types in one operator are not refused, and the wider operand keeps its value: an `i64` field of 1000
>   plus a `u8` of 1 is 1001.
> - `&`, `|` and `^` of two integers of 8 or 16 bits give a value with no width: with a `u8` of 250 and a `u8` of 201,
>   `(a & b) + 127` is 327, not 71. The warning `value_change` says that release 0.11 gives the result the type of the
>   operands.
> - A number that `vec_get` or `map_get` gives calculates in 64 bits, whatever the collection holds. The warning
>   `value_change` says that release 0.11 gives it the type of the element or of the value.
>
> The native back end takes an `i32` parameter, and a cast to `i32` or `u32` with the name that holds its value. It
> refuses by name `i32` and `u32` in a constant, a result, a field, a calculation and a `let` with a written number, and
> a `u32` parameter.

### Integer division and remainder

For two operands of one integer type and a `b` that is not zero, `a / b` is the quotient truncated toward zero, and
`a % b` is `a - (a / b) * b`, so a result other than 0 has the sign of `a`: `(0 - 7) / 2` is -3, and `(0 - 7) % 2` is
-1. A `b` that is zero makes the [defined stop](./memory.md#the-defined-stop) with the exit status 79. The smallest
value of a type divided by -1 is that value, and the remainder is 0 ([Numeric
precision](./stdlib.md#numeric-precision)). The `mean` of an integer tensor rounds in the same way and divides by the
exact count of the elements ([Reductions](./ir.md#reductions)). A `mean` over an [empty axis](./ir.md#empty-axes) has
no value and is no division by zero.

### Floating-point remainder

For two operands of the same type `f32` or `f64`, `a % b` is the truncated remainder and has that type. Its
value is `a - n * b`, where `n` is the quotient `a / b` truncated toward zero to an integer, computed exactly:
the result is the exact value and is never rounded. A nonzero result has the sign of `a`, and its magnitude is
less than the magnitude of `b`. Operands of two different float types are a dtype mismatch and MUST be
refused at check time with [`E2004`](./errors.md#e2004-dtype-mismatch-in-binary-operation).

The special cases below are normative and complete for `f32` and `f64`. The first row that matches decides
the result. [Canonical NaN](./types.md#canonical-nan) gives the bits of a NaN wherever they can be seen.

| Row | Left operand `a` | Right operand `b` | `a % b` |
|-----|------------------|-------------------|---------|
| 1 | NaN | any value | NaN |
| 2 | any value | NaN | NaN |
| 3 | infinite | any value | NaN |
| 4 | finite | zero (`+0.0` or `-0.0`) | NaN |
| 5 | finite | infinite | `a` |
| 6 | zero (`+0.0` or `-0.0`) | finite and not zero | `a` (the zero keeps its sign) |
| 7 | finite and not zero | finite and not zero | the truncated remainder; a zero result has the sign of `a` |

### Bitwise and shift operators

`&`, `|`, `^`, `<<` and `>>` are the bit operators (`BitwiseTail` of [`grammar-syntax.ebnf`](./grammar-syntax.ebnf)),
and `~` is the bitwise complement (`UnaryOperator`). A bit operator never stands beside another bit operator or an
arithmetic operator without parentheses (rule 5 of [Precedence rules](#precedence-rules)). An integer type is a type
that [Casts](#casts) names so. The rows below are the complete rule for the operand types and the values. `N` is the
width in bits of the type `T` of the left operand, or of the operand of `~`.

| Row | Expression | Operands | Type | Value |
|-----|------------|----------|------|-------|
| 1 | `a & b`, `a \| b`, `a ^ b` | `a` and `b` have the same integer type `T` | `T` | The bitwise and, or and exclusive or of the two's complement bits of `a` and `b`. |
| 2 | `a << c` | `a` has an integer type `T`; `c` has an integer type | `T` | The low `N` bits of `a` times 2 to the power `s`, in two's complement for a signed `T`. |
| 3 | `a >> c`, `T` signed | as row 2 | `T` | The arithmetic shift: the floor of `a` divided by 2 to the power `s`. |
| 4 | `a >> c`, `T` unsigned | as row 2 | `T` | The logical shift: the floor of `a` divided by 2 to the power `s`. |
| 5 | `~a` | `a` has an integer type `T` | `T` | Each of the `N` bits of `a` inverted, in two's complement for a signed `T`: `~0` is -1 for `i64`, and 255 for `u8`. |

The shift count `s` is the value of `c` modulo `N`, so a count is always from 0 to `N - 1`; a negative `c`
uses its two's complement value modulo `N`. For `T` = `i64`: `1 << 64` is 1, `1 << 65` is 2,
`1 << (0 - 63)` is 2, and `(0 - 17) >> 2` is -5. No operator of this group traps, and every result is
bit-identical on every substrate. `0 - 17 >> 2` has no derivation and MUST be refused with `E1106`; `0 - (17 >> 2)`
gives -4.

Operands of two different integer types for `&`, `|` or `^` MUST be refused at check time with
[`E2004`](./errors.md#e2004-dtype-mismatch-in-binary-operation). An operand of this group whose type is neither an
integer type nor `unit`, for example a `bool`, an `f32` or an `f64`, MUST be refused at check time with
[`E2005`](./errors.md#e2005-invalid-dtype-for-operation); `~true` is refused so. The compound assignments `&=`, `|=`, `^=`, `<<=` and
`>>=` ([Bindings and assignment](#bindings-and-assignment)) use these rules.

### Casts

`e as T` (`CastExpression` of [`grammar-syntax.ebnf`](./grammar-syntax.ebnf)) converts the value of `e` to the
type `T`, and its type is `T`. The rows below are the complete rule, and every row is bit-exact on every
substrate. An integer type is one of the primitive integer types: `i8`, `i16`, `i32` and `i64` are signed, and `u8`,
`u16`, `u32` and `u64` are unsigned ([Type formation](./types.md#type-formation)). `N` is the width in bits of the target type. "Canonical NaN" is the bit pattern of
[Canonical NaN](./types.md#canonical-nan) for `T`.

| Row | Type of `e` | Type `T` | Value of `e as T` |
|-----|-------------|----------|-------------------|
| 1 | integer type | integer type | The value modulo 2 to the power `N`: a signed `e` is sign-extended and an unsigned `e` is zero-extended, and the low `N` bits are the result, in two's complement for a signed `T`. `4294967297 as i32` is 1, and `2147483648 as i32` is -2147483648. |
| 2 | integer type | `f32` or `f64` | The value rounded to the nearest value of `T`, ties to even. |
| 3 | `f32` or `f64` | integer type | The value truncated toward zero. A value outside the range of `T`, an infinity too, gives the nearest bound of `T`. NaN gives 0. `2.9 as i64` is 2, `(0.0 - 2.9) as i64` is -2, and `1.0e30 as i32` is 2147483647. |
| 4 | `f32` | `f64` | The same value, exact. NaN gives the canonical NaN. |
| 5 | `f64` | `f32` | The value rounded to the nearest `f32`, ties to even. A value whose rounded magnitude is greater than the largest finite `f32` (an overflow) gives the infinity of its sign. NaN gives the canonical NaN. |
| 6 | `bool` | integer type | `false` gives 0, and `true` gives 1. |
| 7 | any type, a tensor type too | the same type | The identity: the value of `e`. |
| 8 | an `enum` with no payload in any variant | integer type | The [number](#numbers-of-variants) of the variant as an `i64`, then row 1. With the number 300 of `E::A`, `E::A as i64` is 300 and `E::A as u8` is 44. |

**The type of a cast.** The type after `as` is a primitive type name or a name, also a qualified one, with no
type-argument list (`CastType`). A `<` after a cast is therefore always a comparison: `x as i64 < y` and `x as T < y`
compare the cast with `y`. A cast to a type with type arguments, such as `x as Option<i64>`, and a cast to a
parenthesised type, such as `3 as (i64)`, have no derivation and MUST be refused with `E1101`.

A cast that the table does not list MUST be refused at check time with [`E2016`](./errors.md#e2016-invalid-cast). An
integer or a float has no cast to `bool`: the program writes a comparison, such as `x != 0`. An `enum` with a payload
in some variant has no cast to a number, as it has no `==`, and nothing but the `enum` itself has a cast to an `enum`:
`255 as E` is refused. Rows 1 and 7 give the same value for an integer type cast to itself. A cast between `f32` and
`f64` (rows 4 and 5) is a place where the bits of a NaN are seen, and row 7 is none ([Canonical
NaN](./types.md#canonical-nan)).

### Grammar reference

For the complete formal grammar including precedence, see:
- **Lexical grammar**: [`grammar-lexical.ebnf`](./grammar-lexical.ebnf)
- **Syntax grammar**: [`grammar-syntax.ebnf`](./grammar-syntax.ebnf) (expression precedence encoded in production
  rules)

### Lookahead of the grammar

Every choice of the syntactic grammar is decided by at most three tokens of lookahead, with two stated one-token
rules of the parser beside the grammar. The first is the head rule: in the head of `if`, `while`, `for` and `match`,
an identifier followed by `{` starts the block, and a record literal there is written in parentheses
([Record literals](#record-literals)). The second is the statement reading rule: where a statement can start, the
token `if`, `match`, `{`, `while`, `for` or `loop` starts a block-like statement
([Block-like statements](#block-like-statements)). With the tail expression of a block, which the token after the
common form decides (a `;` or an assignment operator makes a statement, the closing `}` makes the tail), these are the
three choices that a check of the grammar names as not decided by three tokens alone. The check also names choices
where a word of the grammar (such as `i64` or `tensor`) or the wildcard `_` could be read as an identifier; the token
rules decide them: `_` is never an identifier ([Identifiers](./lexical.md#identifiers)), and a word is decided with at
most two tokens ([Words that the grammar spells out](#words-that-the-grammar-spells-out)). This bound is a rule of the
specification: a change of the grammar that adds a fourth such choice is not accepted, and the grammar check of the
specification repository is the gate that holds it.

### Nesting depth

An implementation MUST accept at least 256 levels of nesting of parentheses, brackets, braces, unary operators and
block-like forms, and a left-associative chain of binary operators, such as `a + b + c`, of any length. Its limit
is one fixed number, the same on every substrate, and it does not depend on the stack of the host. Input that nests
deeper than the limit MUST be refused with `E1108` at the first token past the limit.

## Evaluation order

A program is evaluated in one written order, from left to right, for every form:

1. A binary operator evaluates its left operand, then its right operand. `&&` and `||` evaluate the right operand only
   when the left operand does not decide the result: in `false && e` and in `true || e`, `e` is not evaluated.
2. A call evaluates its arguments from left to right. A method call evaluates the receiver, then the arguments from left
   to right.
3. An index evaluates the base, then the index items in the order in which they are written; the bounds and the step of
   a slice are constant expressions ([Tuple index](#tuple-index)).
4. A record literal evaluates its fields in source order.
5. For `p = e;` and `p op= e;`, the parts of the place `p` are evaluated from left to right (the base before the
   index), then `e`, then the value is stored. `p op= e` reads `p` once, before `e`: in `a[f()] += g();` the call `f()`
   runs, then the element is read, then `g()` runs, then the sum is stored.
6. A trap, such as the [defined stop](./memory.md#the-defined-stop), happens at its point in this order: every
   evaluation before that point has happened, and none after it. It happens also when the program does not use the
   value: `let v = xs[5]; return 5;` with two elements in `xs` makes the stop.

The bounds of a counting `for` loop are evaluated once, the first bound first, before the first iteration
([Loops](#loops)). This order is part of the bit-identity of a build: a program with effects has one result.

## Types

The type system relevant to Core v1 consists of:

- **Scalar types**: the primitive types `i8`, `i16`, `i32`, `i64`, `u8`, `u16`, `u32`, `u64`, `f32`, `f64`, `bool`
  and `unit` ([Type formation](./types.md#type-formation)).
- **Tensor types**: `Tensor<D, S>`, parameterised by a `dtype` `D` and a **shape** `S`; both arguments are written. A
  dimension of a shape is an integer literal, the name of a `const` of the type `i64` in scope, or a
  [size of the function](./shapes.md#sizes-of-a-function) (`Dimension` of
  [`grammar-syntax.ebnf`](./grammar-syntax.ebnf)).
- **Shape descriptors**: ordered lists of dimensions. Shapes appear in type annotations and IR
  metadata. Device placements MAY be attached but are otherwise outside the Core v1 scope.

## Tensor operations

Surface syntax maps to the Core IR instruction set:

- **Arithmetic**: `+`, `-`, `*` and `/` lower to `BinOp` ([IR spec](./ir.md#binary-operations)).
- **Type checking for arithmetic**: operands MUST share a dtype. A plain operator on two tensors needs one shape, and a
  scalar operand extends to the shape of the tensor operand
  ([Tensor operators and broadcasting](#tensor-operators-and-broadcasting)).
- **Dotted operators**: `.+`, `.-`, `.*`, `./` and `.%` broadcast: the operands share a dtype, and the shapes follow
  the [broadcasting rules](./shapes.md#broadcasting). Operands of two different dtypes MUST be refused at check time
  with [`E2004`](./errors.md#e2004-dtype-mismatch-in-binary-operation). A dotted operator on two numbers or tensors
  that expands no operand MUST be refused at check time with
  [`E3016`](./errors.md#e3016-dotted-operator-with-no-expansion). When more than one code fits, the
  [order of the catalog](./errors.md#order-of-codes-in-an-operator-expression) holds.
- **Tensor constructor**: `tensor(e)` and `tensor(e, dtype: D)` (`TensorConstructor`) make a tensor from the value of
  `e`. Its shape is the shape of `e`: a scalar `e` gives rank 0, and an array literal gives its dimensions
  (`tensor([[1, 2], [3, 4]])` has the shape `[2, 2]`), and a tensor `e` gives its shape. With a dtype argument the
  dtype is `D`; without one it is the type of a scalar `e`, the element type of an array `e` at every nesting level,
  or the dtype of a tensor `e`, which MUST be a dtype (`i32`, `i64`, `f32` or `f64`); another type, such as `bool`, a
  tuple, a struct or `String`, MUST be refused at check time with
  [`E2005`](./errors.md#e2005-invalid-dtype-for-operation). The dtype argument is not an expected type for `e`. When
  `D` differs from the element type of `e`, each element is converted as `as` converts it where the [cast
  table](#casts) gives a cast from that type to `D` (`tensor(3, dtype: f32)` holds `3.0`); where the table gives no
  such cast, or the element is an enum value (`tensor([E::A], dtype: i64)`), the constructor MUST be refused at check
  time with [`E2016`](./errors.md#e2016-invalid-cast).
- **Reductions**: `sum(x, axes, keepdims)` and `mean(x, axes, keepdims)` lower to `Sum`/`Mean`.
- **Shape ops**: `reshape`, `transpose`, `expand_dims`, and `squeeze` mirror their IR counterparts.
- **Indexing**: slicing/index expressions lower to `Index`, `Slice`, or `Gather` depending on syntax.
- **Linear algebra**: `dot`, `matmul`, and `conv2d` are available as intrinsic functions mapping to the
  IR operations described in [Core IR](./ir.md#linear-and-tensor-algebra). `matmul` requires rank-2 or
  higher operands and validates contracting dimensions before emission.

Implementations MUST reject programs that request unsupported operations or incompatible shapes
according to the verification rules in [Core IR](./ir.md). The code is never an E4xxx code: those codes are for IR text
only ([E4xxx](./errors.md#e4xxx-verification-errors)).

## Relationship to Core IR

Compilation of the surface language yields canonical IR modules that obey:

- **SSA-style value production** via ordered `ValueId`s.
- **Explicit tensor metadata** for dtype and shape.
- **Deterministic lowering** enabling repeatable autodiff and MLIR generation.

### Canonical translation pipeline

Surface constructs lower to the Core IR through a deterministic, type-directed
pipeline:

1. **Symbols become inputs**: every free variable in the expression context
   materialises as an `Input` instruction that records its declared type and
   shape metadata.
2. **Literals become constants**: scalar or tensor literals emit
   `ConstTensor` instructions with dtype and shape encoded explicitly.
3. **Operators become IR instructions**: arithmetic expressions lower to `BinOp`
   (with `Add`, `Sub`, `Mul` or `Div` semantics) and other intrinsic operations map to
   the IR instruction set described in [Core IR](./ir.md).
4. **Outputs are explicit**: the last produced `ValueId` is marked as the
   module output to preserve the single-definition rule.

Implementations are expected to reuse the type system rules in
[Types](./types.md) during translation so that invalid programs are rejected
before IR is emitted.

Language features beyond this tensor core (e.g. generics) are covered in the broader v1.0
specification but are not required for Core v1 conformance.

## Core v1 scope

[`grammar-syntax.ebnf`](./grammar-syntax.ebnf) marks every form that is written for a later edition with the words
"NOT IN CORE v1". Read without its marked parts, the grammar is the Core v1 grammar. The marked forms are: function
types (`fn(T) -> U`), function expressions (`fn(x: T) -> U { }`), the type `diff T`, module blocks (`module m { }`),
the statement `defer { }`, the bounds of a `trait` (`trait T: U { }`), type parameters on `struct`, `enum`, `trait`
and `type` declarations, type arguments on user-declared types, the type arguments of a method call (`e.m::<A>(x)`),
and the string slot of an enum variant (`A = "a"`, [Attributes](#attributes)). A marked form is not part of Core v1: a
conforming implementation refuses it or documents it as an extension, but a function type MUST always be refused with
[`E1105`](./errors.md#e1105-form-that-mind-writes-another-way). The type `diff T` MUST be refused with the same code
where the implementation does not document it as an extension. [Core v1 forms](./core-v1-forms.md) lists the status of
each form.

## Attributes

An attribute is written `#[name]` or `#[name(arg, ...)]` (`Attribute` of
[`grammar-syntax.ebnf`](./grammar-syntax.ebnf)). An argument is an identifier, a literal, or a name and a literal joined
by `:` (`#[requires(mind_spec: "1.2")]`); the form `name = literal` has no derivation. The spelling without `#`,
`[name]`, is not an attribute; inside a block it reads as an array expression.

Attributes stand before an item, first, before `pub` and before the word that starts the item (`ModuleItem`): one
order for every item kind, so `#[test] pub fn t() { }` has one derivation. An attribute is admitted by one table, keyed
by its name, the kind of the item that it stands before, and its argument form. The table below is that table.

| Name | Item | Argument form | Meaning | Status |
|------|------|---------------|---------|--------|
| `raw_memory` | a function declaration | none, or `(sealed)` | [Raw memory](./memory.md#raw-memory) | Core v1 |
| `test` | a function declaration at module level with no parameter and the result type `unit` | none | the function is a test | Core v1 |
| `grad` | a function declaration `f` | `(g, p1, ..., pk)`: identifiers, `p1` to `pk` parameters of `f` | declares the function `g` with the sizes and the parameters of `f`; the result of `g` is the gradient of `f` with respect to `p1` to `pk` | Core v1 |
| `repr` | a `struct` declaration | `(C)` | [Struct layout attribute](./ffi.md#struct-layout-attribute) | extension |
| `requires` | the module line `module m;` | `(mind_spec: "M.N")` | [Versioning](./versioning.md) | extension |
| `bimap` | an `enum` or a `const` declaration at the top level of a file | none | derives the functions of a two-way table, below | extension |

An attribute whose name has one segment MUST be refused at check time with
[`E2502`](./errors.md#e2502-invalid-attribute) when the table has no row for its name, the item kind and the argument
form: `#[fast] struct S { a: i64, }`, `#[repr(packed)] struct S { a: i64, }`, `#[repr(C)] fn f() { }`,
`#[test] fn t(x: i64) { }` and `#[test] fn t() -> i64 { return 0; }` are refused. The one exception is
`__bimap_generated`, below. A row marked "extension" holds for an implementation that provides the form;
the module line is not derived by the Core v1 grammar. A `requires` whose
version is newer than the version that the implementation supports MUST be refused at check time with `E2502`.

### Two-way tables

The attribute `bimap` reads a declaration as a table of pairs of a key and a string, and derives
three `pub` functions from it:

| Declaration | Key and string of a pair | Functions |
|-------------|--------------------------|-----------|
| `enum HttpStatus { Found = "found", NotFound, }` | the place of the variant, from 0; its slot `= "..."`, or its name where it has no slot | `http_status_count() -> i64`, `http_status_to_str(k: i64) -> String`, `http_status_from_str(s: String) -> i64` |
| `const HTTP_STATUS = [(200, "OK"), (404, "Not Found")];` | an integer literal from 0 to 4294967295; a string literal | the same three |
| `const COUNTRY = [("US", "United States"), ("JP", "Japan")];` | two string literals | `country_count() -> i64`, `country_value(s: String) -> String` from the key, `country_key(s: String) -> String` to the key |

The function `_count` gives the number of pairs. For an argument that is in no pair, `_from_str` gives -1 and the other
functions give `""`. The names start with the name of the declaration in small letters. For an `enum`, `_` stands before
each capital letter that is not the first character; for a `const`, only between a small letter and a capital letter:
`HTTPStatus` gives `h_t_t_p_status` for an `enum` and `httpstatus` for a `const`. A table of two strings derives two more
functions, for the implementation only: `__bimap_country_key_idx` and `__bimap_country_value_idx`. A derived function is
an item of the module ([Module level](#module-level)) in the place of its declaration.

The `enum` stays a type. The `const` is only the table: it has no type, and its name is no value:
`let a = HTTP_STATUS;` MUST be refused at check time with
[`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner). As a dimension of a type, as the length of an array
type or as the count of a repeat form it is the name of no constant, with the code of that place. An item of a list of
sizes (`zeros([HTTP_STATUS])`) and a bound of a range pattern are values here. These faults MUST be refused at check
time too: two equal keys ([`E2017`](./errors.md#e2017-bimap-duplicate-key)), two equal strings
([`E2018`](./errors.md#e2018-bimap-duplicate-value)), an empty table and a variant with a payload
([`E2019`](./errors.md#e2019-bimap-non-total-table)), another form of a pair or of the table
([`E2020`](./errors.md#e2020-bimap-non-nice-pair-value)), a derived name that a function declaration, the function of
an attribute `grad` or another derived function has ([`E2021`](./errors.md#e2021-bimap-generated-name-collision), not
`E2720`), and the attribute `__bimap_generated` before a function of a module with a table
([`E2022`](./errors.md#e2022-reserved-marker-attribute), not `E2502`).

### Tool attributes

An attribute whose name has two segments, `#[tool.name]` or `#[tool.name(arg, ...)]`, is a tool
attribute. Its first segment MUST be listed in the project file `Mind.toml`
([Project layout](./package.md#project-layout)); otherwise the attribute MUST be refused at check time with `E2502`.
The compiler checks its form and gives it no meaning. A tool attribute MUST NOT change a byte of the artifact: the IR
bytes and the native image of a program are the same with and without it. This proof is a gate of the reference
compiler repository: it compares the IR bytes and the native image with and without the attribute, and a mutant that
changes one byte turns it red. A name of
three or more segments, such as `#[a.b.c]`, has no derivation.

## Raw memory

Raw memory, the attribute `raw_memory` and its refusals are defined in
[Memory model](./memory.md#raw-memory).

## Entry function

The entry function of a program is the function named `main`. The check accepts a source with no `main`. An
executable build needs one `main` at the top level of the program; a build with none MUST be refused with
[`E2403`](./errors.md#e2403-invalid-entry-function). `main` MUST have no parameter, and its
result type MUST be `i64` or `unit`; an alias of one of them is that type.
As for every function, the result type `unit` may be omitted or written:
`fn main() -> i64 { ... }`, `fn main() { ... }` and `fn main() -> unit { ... }` are the forms. A `main` with a
parameter or with another result type MUST be refused with `E2403` by the check and by the build. When `main` returns
the `i64` value `v`, the process status is the low 8 bits of `v` in two's complement, read as an unsigned number from 0
to 255, on every substrate: the result 300 gives the status 44, and the result -1 gives the status 255. When the result
type of `main` is `unit`, the process status is 0.

## Bindings and assignment

`let p = e;` binds the names of the pattern `p` ([Patterns and match](#patterns-and-match)); a `let` pattern may be
nested, such as `let ((a, b), c) = ((1, 2), 3);`. `let mut p = e;` binds every name of `p` as a mutable binding; one
`mut` stands per `let`. `let _ = e;` evaluates `e` and drops the value: `_` binds nothing. A name that a `let` without
`mut`, a parameter of a function, the pattern of a `for` or the pattern of a `match` arm binds is not mutable. A later
`let` of the same name is a new binding and not an assignment, so `let x = 1; let x = 2;` is valid.

### Scope

A binding of a `let` holds from the end of the statement to the end of its block, a binding of a `match` arm
in the guard and the body of the arm, and a binding of a `for` in one pass of the loop. After that the outer name is
seen again: `let x = 4; if c { let x = 90; } return x;` returns 4. Of the bindings around it, the body of a closure sees
only its capture.

### Assignment

Assignment is a statement and has no value: `p = e;` and `p op= e;` (`ExpressionStatement` with an
`AssignmentOperator`). A chain `a = b = c;` and an assignment inside an expression, such as `if x = 1 { }` or
`f(x = 1)`, have no derivation and MUST be refused with `E1107`. The left operand of an assignment or of a compound
assignment is a place: a name, or a chain of index, field and tuple-index accesses on a name (`x`, `a[i]`, `p.f`,
`t.0`, `a[i].f.1`). An index with a slice is no left operand of an assignment or of a compound assignment, and neither
is a chain in which one access is an index of a tensor of rank 2 or more
([Indexing a tensor](./shapes.md#indexing-a-tensor)). The name at the start of the chain is the root of the place. An
assignment or a compound assignment to a place needs the root name to be declared with `let mut`; a `const` is never the
root of a place. The one exception is a parameter of the type `&mut [T]`, which gives the right to store in its elements
([Slice call implementation boundary](./types.md#slice-call-implementation-boundary)). A method call that changes a
container needs `let mut` too, and a library function that takes a container and gives it back, such as
`vec_push(p, 1)`, does not ([Changing a container](./memory.md#changing-a-container)). A left operand that is not a
place, a place whose root is not mutable, and a place whose root is a `const` MUST be refused at check time with
[`E2402`](./errors.md#e2402-invalid-target-of-a-change): after `let a = [1, 2];`, the statement `a[0] = 5;` is refused.
A left operand in parentheses has no derivation, a tuple too: `(x) = 5;`, `(x + 1) = 5;` and `(a, b) = (1, 2);` MUST be
refused with [`E1101`](./errors.md#e1101-unexpected-token) at the operator, and for a place the message names the form
without parentheses, `x = 5;`. The right operand of `=` MUST have the type of the place, which is also the type of a
literal there ([Type of a literal](./types.md#type-of-a-literal)), or a number type that changes to it without a cast
([Implicit change of a number type](./types.md#implicit-change-of-a-number-type)); otherwise the statement MUST be
refused at check time with [`E2001`](./errors.md#e2001-type-mismatch): after `let mut x = 1;`, the statement `x = true;`
is refused. Where the trigger of a narrower code fits, that code holds, as that section says.

The compound assignment operators are `+=`, `-=`, `*=`, `/=`, `%=`, `<<=`, `>>=`, `&=`, `|=` and `^=`; each is
written with no space in it (`<<=` and `>>=` are formed from joined tokens, the others are one token each,
[Tokens](./lexical.md#tokens)), so `x + = 2` is refused. `x op= e` means `x = x op e`, where `op` is the operator
before the `=`, and the place
`x` is evaluated once: in `a[f()] += 1` the call `f()` runs once. The order is that of
[Evaluation order](#evaluation-order). The rules of `op` for the types of its operands apply.

### Closure binding

`let f = |n; x: i64| -> i64 { x + n };` (`ClosureExpression`) binds a closure with one capture,
`n`, and one parameter, `x`, and `f(3)` calls it. The `let` is a statement of the body of a function, not of a block
inside it, its pattern is a name with no `mut` and no type, and the parameter has another name than the capture; every
other closure bar, also in an inner block, as an argument, as a result or in an expression, MUST be refused with
[`E1105`](./errors.md#e1105-form-that-mind-writes-another-way). The capture has the type `bool` or an integer type whose
values all fit `i64`; a capture of another type MUST be refused at check time with
[`E2001`](./errors.md#e2001-type-mismatch). The parameter and the result can have any type. The body has the
result type of the closure, and a `return` in it ends the call of the closure. The capture takes the value
that the name has when the `let` runs, and a later change of the name is not seen: after `let mut n: i64 = 5;`, this
`let` and `n = 1;`, `f(3)` is 8. An assignment to the capture in the body MUST be refused at check time with
[`E2402`](./errors.md#e2402-invalid-target-of-a-change). The name of a closure is no value: `let g = f;`, `h(f)`,
`return f;` and `f` as the capture of another closure MUST be refused at check time with
[`E2037`](./errors.md#e2037-function-name-used-as-a-value). The body sees the parameter, the capture, its own bindings
and the names of the module; another local name of the function MUST be refused at check time with
[`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner).

### Statement types

`e;` evaluates `e` and discards its value; only the tail expression of a block gives the block its
value. A `push` as the tail of a block of the type `unit` is a statement
([Changing a container](./memory.md#changing-a-container)). The body of a function has the result type of the function:
`fn f() -> i64 { 2; }` and `fn f() -> i64 { let x = 1; }` MUST be refused at check time with
[`E2001`](./errors.md#e2001-type-mismatch). An `if` without `else` has the type `unit`. Divergence is a property of the
text alone: `return`, `break`, `continue`, a `loop` that no `break` ends, a call of `panic` or `unreachable` as a
statement, as the tail of a block or as the body of an arm, a block that ends in one of these, and an `if` or a
`match` all of whose branches diverge, diverge; `while` and `for` never diverge. No
declaration and no binding can take the names `panic` and `unreachable`
([`E2042`](./errors.md#e2042-predeclared-name-taken-by-a-declaration-or-a-binding)). A body, a branch or a block that
diverges satisfies every expected type: `let x: bool = { return 3; };` is valid. The fault of a missing value is
reported at the `{` of the block that ends with no value: the body, a branch at its end, or another block where a value
is expected. A block that ends in a tail expression of another type, an `if` without `else` and a loop too, has the
fault at that expression. When that expression is an `if` with `else`, a `match` or a block, the fault stands in each
branch, arm or inner block that ends with a value of another type, by the same rule.

> **Reference compiler 0.10.9.** A function with a result type that can come to its end without a value is built, with
> the warning `no_value` at its closing brace, and such an end gives 0, or an empty value. A `return;` without a value in
> a function that names a result has the same warning and gives the same value. Where the result type has no empty value,
> such as a `Result`, the program stops at such an end with the exit status 77. Release 0.11 refuses these functions. A
> call whose value is read is refused with `E2001` where no way of the function gives a value.

## Loops

`while c { ... }`, `for p in e { ... }` and `loop { ... }` are expressions (`WhileExpression`, `ForExpression` and
`LoopExpression` of [`grammar-syntax.ebnf`](./grammar-syntax.ebnf)). A `while` loop and a `for` loop have the type
`unit`, and their value is `()` ([The unit value](./types.md#the-unit-value)): after `let u = while c { };`, `u` is `()`.
`loop B` runs the block `B` again and again until a `break` ends it: a `loop` that a `break` ends has the type `unit`,
and a `loop` that no `break` ends diverges, so `fn f() -> i64 { loop { return 1; } }` is valid. A loop that stands as a
statement is a [block-like statement](#block-like-statements) and takes no `;`. The body of each of the three loops has
the type `unit`: a body that ends in a value of another type, as in `while n < 3 { n += 1; n }`, MUST be refused at
check time with [`E2001`](./errors.md#e2001-type-mismatch).

### Counting loops

`for p in a..b B` counts from `a` up to `b`, `b` not included, and `for p in a..=b B` counts from
`a` up to `b`, `b` included. `a` and `b` MUST have one integer type, and `p` binds a value of that type: two integer
types are refused with `E2004`, and a bound of any other type with `E2005`. A literal bound takes the type of the other
bound ([Type of a literal](./types.md#type-of-a-literal)). They are evaluated once, `a` first, before the first
iteration. The loop `a..b` is empty when `b <= a`, and the loop `a..=b` is empty when `b < a`. The counter never
overflows: a loop `a..=b` whose `b` is the largest value of the type runs its last iteration with `b` and ends. `..` and
`..=` stand only in the header of a `for` loop and, for `..=`, in a [range pattern](#patterns-and-match): a range is not
a value, so `let r = 0..4;` and `a[1..3]` have no derivation and MUST be refused with `E1101`; the message for an index
names the slice form `a[1:3]`. Without `..` or `..=`, the expression after `in` is an ordinary expression. A value
there that is no fixed array, no container and no slice, such as a number, a struct, a tuple or an `Option`, MUST be
refused at check time with `E2001`: `for x in 5 { }`.

> **Reference compiler 0.10.9.** The reference does not yet give `p` the type of the bounds: the counter of
> `for i in 0..n` is an `i64`, also with an `i32` or a `u8` bound, so `i * i` is not cut. A range that starts at a
> `u64` value has a `u64` counter.

### Loops over containers

A `for` loop over a fixed array, a container ([Records and containers](./memory.md#records-and-containers)) or a slice
reads its length one time, at the start of the loop. For each index from 0 to that length minus 1, in order, one
iteration binds the pattern to the element at that index, as it is when the iteration starts: in
`for x in a { a[2] = 9; }` the third `x` is 9. When the expression after `in` is a place, such as a name or a
field, the loop reads the elements of that place and makes no copy of it: in `for x in s.a { s.a[2] = 9; }` the third
`x` is 9 too, and after `a = [7, 8, 9];` in the body the next iteration binds the element of the new array. An index in
the place, and every expression that is no place, such as a slice `a[0:3]`, is evaluated once, before the first
iteration. Elements that are added during the loop are not visited, and an element that is no longer there when its
iteration starts makes the [defined stop](./memory.md#the-defined-stop) of an index outside the container, with
[`E6001`](./errors.md#e6001-out-of-bounds-index).

## Block-like statements

The six forms `if`, `match`, a block, `while`, `for` and `loop` may stand as a statement with no `;` after them
(`BlockLikeStatement` of [`grammar-syntax.ebnf`](./grammar-syntax.ebnf)). A `defer` statement takes no `;`
either: it ends at the closing brace of its block (`DeferStatement`), so `defer { };` has no derivation and
MUST be refused. Every other statement ends with its `;` ([Statement separators](#statement-separators)).

**Reading rule.** Where a statement can start and the next token starts one of the six forms (`if`, `match`, `{`,
`while`, `for` or `loop`), the form is read as a `BlockLikeStatement` and ends at its closing brace (for an `if` with
`else`, the closing brace of its last block); what follows starts a new statement. This is a one-token rule of the
parser ([Lookahead of the grammar](#lookahead-of-the-grammar)). An operator (each one of
[Tokens](./lexical.md#tokens), also `=` and `?`, and `as`), `(` or `[` after that closing brace on the same line MUST
be refused at check time with
[`E2001`](./errors.md#e2001-type-mismatch), because nothing takes the value of the form, whether the token starts an
expression or not: `if c { 1 } else { 2 } - x;`, `if c { 1 } else { 2 } + 3;`, `if c { } (3);` and `if c { } [3];`. On
the next line it starts a new statement, such as `- 3;` or `(3);`. Two cases come before the reading rule:

1. When the next token after that closing brace is `;`, the form and the `;` are an `ExpressionStatement`.
   So `while c { };` is a program, and `if c { 1 } else { 2 };` discards the value of the `if`.
2. When nothing but the closing brace of the enclosing block follows, the form is the tail `Expression` of
   that block and gives the block its value: `fn f(c: bool) -> i64 { if c { 1 } else { 2 } }` returns 1 or 2.

To use such a form as an operand at the start of a statement, the program writes parentheses:
`(if c { 1 } else { 2 }) + x;`. The diagnostic of a binary operator on the same line, as in
`fn f(c: bool) -> i64 { if c { 1 } else { 2 } - 3 }`, MUST name the form with parentheses,
`(if c { 1 } else { 2 }) - 3`.

**Unit rule.** A `BlockLikeStatement` that is not the tail MUST have the type `unit`; otherwise the source
MUST be refused at check time with [`E2001`](./errors.md#e2001-type-mismatch). A value is discarded only by
an `ExpressionStatement` with `;`. So `if c { 1 } else { 2 } return 0;` is refused, and
`if c { 1 } else { 2 }; return 0;` is valid. The unit rule is not enforced yet: the reference implementation accepts
the first of the two.

## Loop exits

Inside the body of a `while`, a `for` or a `loop`, the statements `break;` and `continue;` end the innermost
loop and start its next iteration, respectively. A `break` or a `continue` that is not inside the body
of a `while`, a `for` or a `loop` MUST be refused at check time with
[`E2401`](./errors.md#e2401-loop-exit-outside-a-loop). A loop exit takes no value and no label, and its
`;` is required ([Statement separators](#statement-separators)): no token of the
[lexical grammar](./grammar-lexical.ebnf) starts with `'`, so `break 'a;` contains an invalid token and
MUST be diagnosed, and `break 7;` has no derivation and MUST be refused with `E1103`. In a `match` arm, `break` and
`continue` are an arm body and take the `,` of the arm ([Patterns and match](#patterns-and-match)).

`break`, `continue` and `loop` are keywords ([Lexical Structure](./lexical.md#keywords)). A source in which one of
them stands where the grammar needs a name or an expression has no derivation and MUST be refused: `let break = 4;` and
`let loop = 1;` with `E1007`, `break - 1;` with `E1103` and `break = 5;` with `E1101`
([Statement separators](#statement-separators)).
`while c { break }` is refused because the `;` of the loop exit is missing.

## Defer

`defer B` (`DeferStatement`) is an extension ([Core v1 scope](#core-v1-scope)). Where an implementation provides it, the
block `B` runs at the end of the block in which the statement stands, on every way out of that block: its end, a
`return`, a `break` or a `continue`. A `defer` that the program did not reach before that way out does not run. Several
of them in one block run in reverse order. The value of a `return` is evaluated before they run: after
`let mut n: i64 = 1;` and `defer { n = 2; }`, `return n;` gives 1. A `return`, a
`break`, a `continue` or a `?` that leaves `B` MUST be refused with
[`E1105`](./errors.md#e1105-form-that-mind-writes-another-way): `defer { return 5; }`. The type of `B` is `unit`; a tail
of another type, as in `defer { 5 }`, MUST be refused with [`E2001`](./errors.md#e2001-type-mismatch). The
[defined stop](./memory.md#the-defined-stop) runs none of them.

## Tuple index

`e.N` (`TupleIndexOperator`) is the element `N` of the tuple `e`, counted from 0: after `let t = (4, 5);`, `t.0` is 4
and `t.1` is 5. `N` is `0`, or a digit from 1 to 9 followed by digits, with no sign, no prefix, no `_` and no leading
zero; `t.01` and `t.1_0` MUST be refused with [`E2404`](./errors.md#e2404-invalid-tuple-index). Directly after the token
`.` the lexer reads a digit run as an integer token ([Tokens](./lexical.md#tokens)), so `t.0.1` means `(t.0).1`, and
`t.0.1e0` is refused with [`E1005`](./errors.md#e1005-invalid-numeric-literal). The type of `e` MUST be a tuple type and
`N` MUST be less than its number of elements; otherwise the source MUST be refused at check time with
[`E2404`](./errors.md#e2404-invalid-tuple-index). An index operator `e[i]` on a tuple has no meaning: when the type of
`e` is a tuple type, `e[i]` MUST be refused with `E2404`, and the diagnostic MUST name the form `e.N`.

`a[s:e:k]` (an `IndexItem` with a `SliceTail`) is a slice: it takes the elements of the axis from the index `s` up to,
and not including, the index `e`, with the step `k`. An omitted `s` is 0, an omitted `e` is the length of the axis, and
an omitted `k` is 1, so for an axis of length `n`, `a[:e]` is `a[0:e:1]`, `a[s:]` is `a[s:n:1]`, `a[:]` is
`a[0:n:1]` and `a[s:e]` is `a[s:e:1]`. The form lowers to the `Slice` operation of
[Core IR](./ir.md#indexing-and-slicing) with these bounds and this step, and the shape of the result follows the shape
rule of that operation: `a[1:3]` takes the elements 1 and 2, and `a[0:4:2]` takes the elements 0 and 2. A slice of an
array `[T; n]` is an array `[T; m]`, where `m` is the length of the result, and it is a copy
([Fixed-array values](./types.md#record-identity-and-fixed-array-values)): `let b: [i64; 2] = a[1:3];` is valid, and a
later store to `a[1]` does not change `b`. A slice of a `Vec<T>` is a new `Vec<T>`, a copy in the same way. An index
or a slice bound outside its axis is the case of [Index bounds](./ir.md#index-bounds). An index and a slice bound MUST
have an integer type, used exactly; another type MUST be refused at check time with
[`E2005`](./errors.md#e2005-invalid-dtype-for-operation), and the message names `as i64`: `a[1.5]` is refused.

The start, the end and the step that a slice writes are constant expressions, and the step is above 0
([Indexing a tensor](./shapes.md#indexing-a-tensor)); an omitted part is always valid. `a[0:n]` with a parameter `n` is
refused with [`E3018`](./errors.md#e3018-slice-bound-or-stride-that-is-not-constant), and `a[::-1]` with
[`E3017`](./errors.md#e3017-slice-step-or-stride).

Inside the brackets of an index and outside any nested pair of `(` and `)`, `[` and `]`, or `{` and `}`, the text `::`
is two slice colons
([Tokens](./lexical.md#tokens)): `a[::2]` is `a[0:n:2]`, and `a[s::k]` is the slice from `s` with the step `k`. A path
there is written in parentheses, `a[(E::B)]`. So `a[E::B]` is the slice from `E` with the step `B`: after
`const E: i64 = 1;` and `const B: i64 = 2;` it is `a[1::2]`. When `E` names a type and not a value, the bound is not a
value, and the name rule refuses the source at check time. The grammar has no range index: `a[1..3]` is not derived ([Loops](#loops)).

## Field access and method calls

`x.f` (`MemberOperator` with no call) is the field `f` of the value `x`. `x.m(a)` (`MemberOperator` with a
`CallOperator`) is a method call: it calls the method `m` of the type of `x` with the receiver `x` and the arguments
`a`, for example `o.unwrap_or(0)` on an `Option<i64>` ([`core` module](./stdlib.md#pattern-matching-support)). One
token after the name decides between the two: a `(` makes the method call. When `x` is an import qualifier, `x.m(a)`
is the call of the member `m` of that module ([Module-qualified references](#module-qualified-references)). `a.b`
resolves to a member of a module when `a` is an import qualifier, else to a method or to a field of the type of `a`.
The methods of a type are the ones that the [Standard Library](./stdlib.md) or, for a slice, its
[section](./types.md#slice-call-implementation-boundary) gives for it, such as `5.abs()`, and the functions of its
`impl` blocks. `impl T for S { fn get(p: S) -> i64 { ... } }` (`ImplDeclaration`) implements the trait `T` for the
type `S` ([Traits and generics](./types.md#traits-and-generics)). The first parameter is the receiver: for a value `p`
of the type `S`, `p.get()` calls `get` with `p`. A free function is no method of the type of its first parameter. A
method call whose `m` is not a method of the type of `x` MUST be refused at check time with `E2410` ("no such
method"): `5.nosuchmethod()` is refused. A field access `x.f` whose `f` is not a field of the type of `x` MUST be
refused at check time with `E2002`, unless `x` is an import qualifier. A wrong number of arguments of a function, a
closure, a method or a variant is [`E2007`](./errors.md#e2007-arity-mismatch). In an expression and in a pattern, a
variant has a list exactly when it has a payload. With `enum E { A, B(i64), }`, `E::A()` as a value or in a `match`
arm MUST be refused with `E2007`, and the message gives the edit `E::A`; the same holds for `None()` with the edit
`None`. The value `E::B` is `E2007` too, and the pattern `E::B` in a `match` arm does not fit and is `E2001`. Every
other wrong list in a `match` arm, such as `E::A(x)`, `E::B()` or `Some(x, y)`, does not fit either and is `E2001`. A
generic method takes its type arguments as `e.m::<A>(x)` (`MemberOperator`); this form is not in Core v1 ([Core v1
scope](#core-v1-scope)). A call of a function has no type-argument list: `id::<i64>(5)` has no derivation and MUST be
refused with `E1101`; a later decision on generics can give it a form. A call writes no size either ([Sizes of a
function](./shapes.md#sizes-of-a-function)).

A call follows only a function name, the name of a [closure binding](#bindings-and-assignment), a variant path
(`E::A(x)`), a predeclared variant name (`Some(x)`) or a method name (`NamePath` and `MemberOperator` of the grammar).
Core v1 has no function values, so a call of any other expression has no derivation and MUST be refused with `E1101`,
with the message "a value is not a function in this edition": `5(3)`, `f(1)(2)`, `(f)(2)` and `(x.m)(a)` are refused.
A call of a name that is bound to another value, as in `let f = 1; f(2)`, and of the name of a type, as in `P(1)` for a
struct, MUST be refused with [`E2409`](./errors.md#e2409-callee-is-not-a-function).

## Record literals

`Name { f: e, ... }` (`NamePath` with a `RecordBody`) builds a value of the struct `Name`. It names each field of the
struct once: a missing field and a field named twice MUST be refused at check time with
[`E2001`](./errors.md#e2001-type-mismatch), and a name that is not a field of the struct as the access of such a field
is ([Field access and method calls](#field-access-and-method-calls)). A missing field is reported at the name of the
literal, a field named twice at its second name, and an unknown name at that name. A literal with a missing field and an
unknown name gets both codes, in the order of the source ([Error recovery](./errors.md#error-recovery)): on
`struct Box { width: i64, height: i64, }`, `Box { width: 1, depth: 2 }` is `E2001` at the name `Box` for the missing
`height` and `E2002` at `depth`. Where the suggestion that
[`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner) gives for the unknown name is the missing field, the
missing field follows from the unknown name: `Box { width: 1, heigth: 2 }` is only `E2002` at `heigth`, and its help
names `height`. The type of a field is also the type of a literal there
([Type of a literal](./types.md#type-of-a-literal)). The fields are evaluated in source order
([Evaluation order](#evaluation-order)). In the head of `if`, `while`, `for ... in` and `match`, an identifier
followed by `{` starts the block, and a record literal there is written in parentheses: `if (P { x: 1 }).x == 1 { }` is
valid, and `if P { x: 1 }.x == 1 { }` has no derivation and MUST be refused with `E1101`, with the form in parentheses
in the message. So `if b { }` reads the same as every other head.

> **Reference compiler 0.10.9.** A record literal that leaves out a field or names one twice is refused with `E2001`.
> The reference also refuses a name that is not a field of the struct with `E2001`, not with `E2002`.

## Patterns and match

A pattern (`Pattern` of [`grammar-syntax.ebnf`](./grammar-syntax.ebnf)) stands in a `let`, in the header of a `for`
and in a `match` arm; every site uses the one `Pattern` rule, so a nested tuple pattern is valid at every site. A
parameter of a function is a name or `_` (`Parameter`); `_` may name several parameters of one function. The pattern
of a `let` and of a `for` MUST be irrefutable: a name, `_`, or a tuple or a record pattern whose parts are all
irrefutable. A refutable pattern there, such as `let Some(x) = o;` or `for 0 in xs { }`, MUST be refused at check time
with [`E2310`](./errors.md#e2310-refutable-pattern-in-a-binding), and the help text names `match`. The one exception
is a bare predeclared variant name (`Some`, `None`, `Ok` or `Err`, with no argument list) as the whole pattern or as
a part of the pattern of a `let` or of a `for`, such as `let None = o;`, `for None in xs { }` or `let (None, x) = p;`:
the name rule below comes first and refuses it with
[`E2042`](./errors.md#e2042-predeclared-name-taken-by-a-declaration-or-a-binding). The forms are:

- **A name** (`IdentifierPattern`): a bare identifier always binds a new name, in every scope. The predeclared variant
  names `Some`, `None`, `Ok` and `Err` are never bound: a bare `None` is the variant `None`. An arm with one of the
  four is no bare name arm, so neither `E2301` nor `E2314` holds for it: a bare `Some`, `Ok` or `Err` there is a
  variant without its list, which is `E2001`.
- **The wildcard** `_` (`WildcardPattern`): it matches every value and binds nothing. `_` is not a name: where an
  expression stands, it has no derivation (`return _;` MUST be refused with `E1101`).
- **A tuple** `(p1, p2)` (`TuplePattern`), **a variant** `E::A`, `E::A(p)` or `Some(p)` (`VariantPattern`), and
  **a record** `P { x, y: q }` (`RecordPattern`). A record pattern names every field of the struct once; `y: _`
  names the field `y` and binds nothing. A field that is left out or named twice MUST be refused at check time with
  [`E2001`](./errors.md#e2001-type-mismatch): on a struct with the fields `x` and `y`, `let P { x } = p;` is refused.
  An unknown name is reported as in a [record literal](#record-literals), alone or beside the field that is left out.
- **A literal** (`LiteralPattern`): an integer literal with an optional `-`, `true`, `false` or a string literal.
- **A range** `a..=b` (`RangePattern`): it matches every integer `v` with `a <= v` and `v <= b`; its bounds are integer
  literals, each with an optional `-`, or `const` names. A range pattern has only the closed form: `a..b` in a
  pattern has no derivation and MUST be refused.
- **Alternatives** `p | q`: the alternatives are tried from left to right, and each alternative MUST bind the same
  names with the same types; otherwise the source MUST be refused with `E2313`: `(x, 0) | (0, y) => 1,` is refused. A
  pattern has no leading `|`: `| 1 => 2,` has no derivation and MUST be refused with `E1101`.

A pattern that does not fit the type of its value MUST be refused with [`E2001`](./errors.md#e2001-type-mismatch) at
every site, except where this section or [`E2007`](./errors.md#e2007-arity-mismatch) names another code:
`let (a, b, c) = (1, 2);` is refused. A refutable pattern in a `let` or in a `for` is `E2310` also when it does not
fit or has an empty list, as in `let Some(a, b) = o;` and `let None() = o;`; a bare predeclared variant name there is
`E2042`. `Some`, `None`, `Ok` and `Err` are the only spellings of those variants: `Option::Some(1)` MUST be refused
with [`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner), and a binding or a declaration that takes one of
these names, such as `let None = 1;`, MUST be refused with `E2042`.

### Match

`match e { arms }` (`MatchExpression`) tries its arms in order. Every arm ends with `,`, the last one too
(`MatchArm`): `0 => { 1 } _ => 2,` MUST be refused with `E1103`, at the point where the `,` belongs. An arm is a
pattern, an optional guard `if c`, `=>` and a body (`ArmBody`). The body is `return` with an optional expression,
`break`, `continue`, or an expression optionally followed by an assignment operator and an expression; an arm with an
assignment is an arm statement of the type `unit`. A body that starts with `{` is a block expression, so
`0 => { 1 } - 1,` is valid and its body is `{ 1 } - 1`. The guard has the type `bool` and is evaluated at most once
per `match`.

```mind
let r = match x {
    0 => 10,
    1..=9 => 20,
    n if n < 0 => { 30 },
    _ => 40,
};
```

A bare unguarded name arm matches every value. When its name is the name of an enum variant or of a `const` item in
scope, the arm MUST be refused, with `E2301` when it is not the last arm and with `E2314` when it is the last arm (an
enum of another module counts only when it is `pub` and this module imports that module or holds it as a module
block); the message gives the fix: the variant pattern `E::A`, or `q.E::A` where the bare head `E` does not name that
enum, for a variant, with one `_` for each part of its payload, as in `E::B(_)`, the guard `n if n == K` for a
constant whose type has `==`, else another name. That is the one report: no arm behind it gets `E2312` ([Error
recovery](./errors.md#error-recovery)). Any other bare unguarded name arm that is not the last arm MUST be refused
with `E2312`, because no later arm can run. A dead arm, which no value can reach because the arms before it together
match every value it matches, MUST be refused with `E2312`: `_` after `true` and `false` is refused. The same holds
for an alternative that no value can reach, and for a pattern that matches no value, such as `5..=1`. A `match` that
does not cover every value of its operand MUST be refused with `E2311`, and the message names one missing case, chosen
by a fixed order: the variants in declaration order, `false` before `true`, and the least integer that no arm covers.
`match b { true => 1, }` is refused, and the message names `false`. An arm with a guard counts neither here nor among
the arms before a dead arm, because its guard can be false: `match x { n if n >= 0 => 1, n if n < 0 => 2, }` is
refused with `E2311`, and `5 if c => 1, 5 => 2, _ => 3,` has no dead arm.

> **Reference compiler 0.10.9.** In a `match` arm, the reference does not yet ask a struct pattern for every field: a
> field that the pattern does not name is not read (`..` may say so). It refuses an unknown field and a field that is
> named twice with `match::struct_pattern` at the arm.

## Statement separators

The separators are the ones that [`grammar-syntax.ebnf`](./grammar-syntax.ebnf) writes. `;` is required after a `let`,
after a `return`, after a loop exit, after an `assert` and after an `ExpressionStatement`, an assignment too; a
`BlockLikeStatement` and a `defer` statement take none ([Block-like statements](#block-like-statements)). Every `match`
arm ends with `,`, the last arm too (`MatchArm`). An item that does not end with a block (`type`, `const`, `import`,
a function signature, also in a `trait`) ends with `;`, and an item that ends with `}` takes none. Checking and building
MUST refuse a source in which one of these separators is missing, with `E1103` at the point where the separator belongs:
`let x = 1` followed by a line `return x;`, `return x }`, `break }`, `import std.vec` with no `;` and `const K = 1` with
no `;` are refused. `E1103` is given only when one inserted `;` or `,` repairs the place; else, and for a form that a
chapter names with `E1101`, such as `5(3)`, the code is `E1101`, as for `return 1, 2;`. A missing separator has no
meaning in the language. A `;` that stands where no statement and no item needs it, such as `fn f() { };` or a lone `;`
in a block, MUST be refused, and the message says "remove the `;`". `mindc check` runs the check of the syntax before
the check of the format, so a missing separator is reported as a syntax fault and not as a difference of format.

`assert` is a keyword, and an assertion is `assert c;` or `assert c, "message";` (`AssertStatement`). `c` has the type
`bool`; a false `c` makes the [defined stop](./memory.md#the-defined-stop). `assert(c, "message");`, a parenthesised
pair whose second element is a string literal, is valid too and means `assert c, "message";`, which is the form that a
source formatter writes. Every other tuple, such as in `assert(c, 9);` and, with a message after it, in
`assert (c, "a"), "b";`, is not a `bool` and MUST be refused at check time with `E2001`.

The word `assert` directly followed by `!`, with nothing between the two, as in `assert!(c);`, MUST be refused with
[`E1105`](./errors.md#e1105-form-that-mind-writes-another-way) at the word `assert`, and the message names `assert c;`
and `assert (!(c));`: a writer who knows a macro of this name means the first, and the tokens alone say the second.
Beside `> =`, where a space breaks the joined angles of one operator ([Tokens](./lexical.md#tokens)), this is the one
place where a space counts between two tokens. In release 0.10 `assert !(c);`, with a space, is valid and asserts that
`c` is false. Planned for release 0.11: `assert` followed by `!` is refused in the same way with a space too.
`assert (!(c));` is valid in both.

> **Reference compiler 0.10.9.** It refuses `assert!(c)` and `assert! (c)` with `E1105`. It does not yet refuse
> `assert!c`, without brackets.

A source formatter MAY read a source in which one of these separators is missing and write it with the
separator. That reading is a repair of the text that the formatter does before it writes the strict form;
it does not make the source without the separator a program of the language, and a checker or a build
MUST NOT accept that source.

## Words that the grammar spells out

The keywords are reserved ([Keywords](./lexical.md#keywords)); among them are `mut`, `loop`, `assert`, `true`, `false`
and `pub`. A keyword where a name stands MUST be refused with `E1007`, one diagnostic at the word: `let mut = 1;`,
`let loop = 1;`, `fn assert() { }` and `fn f(true: i64) { }` are refused.

The syntactic grammar also spells out words that are not keywords (`in`, `as`, `const`, `enum`, `module`,
`extern`, `impl`, `diff`, `tensor`, `dtype` and the primitive type names).
[`grammar-lexical.ebnf`](./grammar-lexical.ebnf) lists them as `ContextualWord`, a rule for documentation: the lexer
produces each of them as an identifier. Each of them has its own positions in the syntactic grammar, and at each
position at most two tokens decide whether the word is the spelled word or a name; there is no search for a derivation.
Where the grammar spells the word out at that position, the word is the spelled word; elsewhere it is a name:
`let diff = 1; return diff;` is valid.

| Source | Meaning |
|--------|---------|
| `tensor(1);` | The tensor constructor: `tensor` directly followed by `(` is always the constructor. |
| `fn tensor(a: i64) { }` | Refused with `E1007`: a function, an import or a closure named `tensor` is refused, because a call of it could not be written. `tensor` stays a valid name of a value. |
| `let _ = 1;` | The wildcard: `_` is a token of its own and not a name. |
| `let x: i64 = 1;` | The primitive type `i64`. |
| `let diff = 1; return diff;` | The name `diff`: no rule spells the word out after `let`. |
| `let mut = 1;` | Refused with `E1007`: `mut` is a keyword. |

## String escapes

The escape sequences of a string literal are `\n`, `\r`, `\t`, `\0`, `\\`, `\'`, `\"` and
`\u{HEX}` (one to six hexadecimal digits, a value of at most `10FFFF` and outside `D800` to `DFFF`), as in
`EscapeSequence` of [`grammar-lexical.ebnf`](./grammar-lexical.ebnf). Any other escape sequence MUST be diagnosed with
[`E1004`](./errors.md#e1004-invalid-escape-sequence).

## Macros are not part of the language (informative)

MIND has no macros. A form such as `println!("x")`, `vec![1, 2]` or `panic!("x")` is not a macro
call and is not part of the language. Use the function form, for example the
`println` and `panic` functions of [Standard Library](./stdlib.md).

## Items and modules

### Module level

A module holds items only (`Module` and `ModuleItem` of [`grammar-syntax.ebnf`](./grammar-syntax.ebnf)): a statement
at module level, such as `let x = 1;`, MUST be refused. An import has one form, `import a.b;`: `use a.b;` is a habit
form of [`E1105`](./errors.md#e1105-form-that-mind-writes-another-way), and its fix is `import a.b;`. Every item form
is reached from `Module`. One file is one module. A module block `module m { ... }` (`ModuleBlock`) is an extension
([Core v1 scope](#core-v1-scope)). Where an implementation provides it, the block has a namespace and a visibility of
its own, as a file has: beside `module m { pub fn f() -> i64 { return 3; } }` the item `fn f() -> i64 { return 4; }`
is valid, and `m.f()` is 3. The attributes of an item come first, then `pub`, then the word that starts the item
([Attributes](#attributes)). The external functions of a program are written in one form, the block
`extern "C" { fn f(x: i64) -> i64; }` (`ExternDeclaration`): `extern "C" fn f();` has no derivation, and an ABI string
other than `"C"` MUST be refused with [`E2502`](./errors.md#e2502-invalid-attribute). The block builds with no flag
and no symbol; a call of `f` needs the symbol at the link ([Scope and stability](./ffi.md#scope-and-stability)). An
enum payload list may end with `,`. An empty one is no payload: in `enum E { A(), B, }` the variant `A()` is the
variant `A` with no payload. A source formatter writes `A`.

A **constant expression** is a literal, the name of a constant, a variant with no payload, or one of these forms made
of constant expressions only: a unary operator, a binary operator, a cast, parentheses around one, an array literal, a
repeat form `[v; n]`, a tuple, a record literal, a field of a record and a place of a tuple. Every other form is none,
such as an index, an `if`, a `match`, a block and a call. Its value is the one that the same expression has in the
body of a function, and it is computed at check time. Where the source needs a constant expression, one that has no
other fault and whose evaluation divides an integer by zero (`/`, `%`, `./` or `.%`) has no value and MUST be refused
at check time with [`E2001`](./errors.md#e2001-type-mismatch): `const A: i64 = 7 / 0;` is refused, also when nothing
uses `A`, and `const Z: [i64; 4] = [0; 4];` is valid.

The initializer of a `const` is a constant expression: `const K: i64 = f();`, `const K: i64 = [4, 5][0];` and
`const K: i64 = if true { 4 } else { 5 };` MUST be refused at check time with `E2001`, and with
`struct A { x: i64, y: i64 }` and `const P: A = A { x: 1, y: 2 };` the constant `const Q: i64 = P.x;` is 1. Each use
of the name of a constant gives a new value of its initializer: with `const S: String = "a";`, `string_len(S)` is 1
also after `string_push_byte(S, 98)`. An initializer may name other constants, in every order of the declarations:
with `const A: i64 = B * 2;` before `const B: i64 = 4;`, `A` is 8. A constant that leads back to its own name, by its
initializer or by its written type (`const A: i64 = A;`, `const A: i64 = B + 1;` with `const B: i64 = A;`, or
`const A: [i64; A] = [1];`), has no value and MUST be refused at check time with
[`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner), not with `E3013`, also when nothing uses it.
Constants that all lead to each other are one group, and a group has one diagnostic: at the first of its declarations
in the source, for a group of several modules in the module of it whose name comes first. The message names the
constants of the group.

The order of the items of a module has no meaning for the use of a name: a function, a type or a constant may stand
after the item that uses it.

A module has one namespace for its items of every kind, its external functions and its import qualifiers; the
parameters of a function, the fields of a struct, the variants of an enum and the functions of a `trait` or an `impl`
block each have their own list. A second declaration of a name in one of them MUST be refused with
`E2720` at the second declaration, and the message names the first: two functions `f`, a struct and a function with
one name, an external function and a function with one name, two parameters with one name and two variants with one
name are refused. For the names of the sizes of a function,
[Sizes of a function](./shapes.md#sizes-of-a-function) gives the rule. Every type name MUST resolve; an unknown type
name MUST be refused with
[`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner), with at most one hint, chosen by a fixed rule (the
least edit distance, then the source order), and no further diagnostic follows from it.

A function MAY have the name of a function of the [standard library](./stdlib.md). A call of that name in the program
then calls the function of the program, and a call inside the standard library calls the function of the library:
beside `fn max(a: i64, b: i64) -> i64 { return 7; }` the call `max(1, 2)` is 7. A function with a predeclared name, such
as `fn Some(x: i64) -> i64`, or with the name of a number type, such as `fn i64(x: i64) -> i64`, MUST be refused with
[`E2042`](./errors.md#e2042-predeclared-name-taken-by-a-declaration-or-a-binding).

`.` follows a value or a module, and `::` follows a type: `q.f()` calls the member `f` of the module `q`, and
`E::A` names a variant of the type `E`. `::` after a module MUST be refused with
[`E2731`](./errors.md#e2731-path-separator-after-a-module), with the edit to the dot form: `m::f()` for a member of the
module `m` is refused, and the fix is `m.f()`. `.` after a type MUST be refused with
[`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner), and the message gives the fix.

There is no glob import (DN-89): an import names one module, and its members are reached through the import qualifier.
`import a.*;` has no derivation and MUST be refused with `E1101`. So a new export of a dependency changes no IR byte
of an importer that stays valid. A new `pub` type can make an importer refused: where a bare name arm has the name of
one of its variants (`E2301`, `E2314`), and where two imports then export the head of a path `E::A` (`E2002`). This
property is a gate of the reference compiler repository: the IR bytes of an importer that stays valid are equal before
and after a new export of its dependency, and a mutant that changes one byte turns the gate red. A binding MUST NOT
take the name of an import qualifier or of a module block in scope; such a binding MUST be refused with `E2730`.

### Numbers of variants

Each variant of an `enum` has a number of the type `i64`. A variant writes it as an integer literal, alone or after
one `-`; a variant without a written number has the number after the one of the variant before it, and the first
variant has 0. In `enum Status { Found = 302, SeeOther, NotFound = 404, }` the numbers are 302, 303 and 404, and in
`enum E { A, B = -7, C, }` they are 0, -7 and -6.

A number outside the range of `i64` MUST be refused at check time with
[`E2408`](./errors.md#e2408-literal-out-of-range), also when it is the one after 9223372036854775807: at the literal,
or at the name of the variant where nothing is written. Two variants with one number MUST be refused at check time
with `E2720` at the name of the second one, and the message names the first: `enum E { A = 1, B = 0, C, }` is refused
at `C`, which has the number 1 of `A`. In an enum without the attribute [`bimap`](#attributes), every other slot
behind the `=`, such as `1.5`, a name, `1 + 2` or `(5)`, MUST be refused with
[`E1101`](./errors.md#e1101-unexpected-token). The slots of an enum with `bimap` are strings and give no number.

Only a cast reads the number ([Casts](#casts)): `Status::NotFound as i64` is 404. A pattern and `==` read the variant.
No value changes to its number by itself: `let x: i64 = Status::Found;` MUST be refused at check time with `E2001`,
and the diagnostic carries the edit `Status::Found as i64`. No number changes to a variant: `404 as Status` is
[`E2016`](./errors.md#e2016-invalid-cast), and a `match` on the number gives the variant. The variants of an `enum`
with a payload in some variant have numbers by the same rules, and in this edition nothing reads them.

### Visibility

`pub` before an item makes the item visible outside its module (`ModuleItem`); an item without `pub` is visible only
in its module. An item without `pub` takes part in no lookup of a name in another module: it hides no `pub` item of
the same name there, and it makes none ambiguous. An `impl` block has no name and takes no `pub`: its functions are
methods of its type in every module, and [`E2702`](./errors.md#e2702-duplicate-impl) and
[`E2705`](./errors.md#e2705-method-that-two-traits-give-to-one-type) count the blocks of all modules. `pub` is a
keyword, and it stands after the attributes of the item and before the word that starts a named item: a function, a
`type`, a `struct`, an `enum`, a `const`, a `trait` or a module block (`pub fn f() -> i64 { 1 }`). There is no export
list: `export` is a reserved word that no rule spells, so `export { f }` and `export f;` MUST be refused. `pub` stands
only before a named item: `pub import a.b;` has no derivation and MUST be refused with `E1101`.

### Module-qualified references

> **Status:** normative correction of specification 1.7.0. Earlier text of the grammar wrote import paths with `::`, which no released reference
> compiler accepted for `import`, and left the meaning of a qualifier unspecified. The separator and
> the qualifier rule below were decided by the specification owner on 2026-10-07.

Import paths separate their segments with `.` (`import a.b;`); the project gives the file of a path
([Project layout](./package.md#project-layout)). An import binds a qualifier in the
module that declares it: the last segment of its path (`b` for `import a.b;`). In that module, a
reference `q.m`, or a call `q.m(args)`, whose head `q` is an import qualifier denotes the `pub` member `m`
of the module that import names. It MUST resolve to that module's member even when another
imported module, or the current module, declares a member named `m`, and it MUST be refused with
`E2002` during checking and artifact-producing builds when that module has no `pub` member `m`; a
refused build MUST leave no artifact. A qualified type `q.T`, a variant path `q.E::A` and a record
`q.S { ... }`, as a value and as a pattern, are Core v1 and follow the same rule; a `q` that is
not an import qualifier is an unknown owner
([Module-qualified type ownership](./types.md#module-qualified-type-ownership)). A local binding never hides an import
qualifier: a binding with the name of an import qualifier in scope is refused with `E2730`
([Module level](#module-level)).

**Implementation status (informative).** The reference resolves qualified types and enum variants by
owner as described in [Types](./types.md) (manifest projects, `cross-module-imports`). It does not
yet select the owner of a qualified function call in `mindc check` and `mindc build`: `q.f(x)` and,
since `cd150ae7` (v0.10.3), `q::f(x)` are parsed to the bare member name `f`, with the
qualifier kept beside the AST by source span, where only the formatter reads it; type checking and
lowering see only the bare member name. Two imported modules that both export a function `f`, called
as `a.f()` and `b.f()`, therefore check without a diagnostic but fail to link
(`multiple definition of 'f'`); measured with `cd150ae7` applied (v0.10.3).
The `mindc test` evaluator is different: under `cross-module-imports` it captures the qualifier
separately and binds the reference to the named import (see
[Conformance](./conformance.md#source-test-execution-and-module-scope)). The reference is not
conforming to this rule for functions until the owner of a qualified call is selected in
`mindc check` and `mindc build`.

## Executable-subset status (informative)

The reference implementation's shipped executable subset (v0.10.x) covers the surface above plus
the constructs listed in [STATUS.md](../../STATUS.md), with the following **honest boundaries** —
documentation MUST NOT present these as complete:

- **Enums + `match`**: the core works end-to-end (unit variants, payload variants including `f64`
  and multi-field payloads, discriminant/`Option`/payload matching). Exhaustiveness checking and
  nested patterns beyond the shipped forms are still maturing.
- **Generics**: a **bounded slice only** — functions with type parameters over scalar types; release 0.10.9 takes one,
  two and three of them. There is no general parametric-polymorphism surface (no user-defined generic
  containers such as a user-defined `Table<K, V>`); trait bounds in a type-parameter list are specified in
  [Types](./types.md) but not implemented.
- **Closures / first-class functions**: **one form only**, the [closure binding](#bindings-and-assignment).
  The refusal of another closure does not have the code `E1105` yet.
  Function values and higher-order functions are future extensions (see
  [Future Extensions](./future-extensions.md)); the compiler rejects the name of a function as a value fail-loud. Since
  v0.10.3 a bare name of a function of the current module, or of a function-only
  standard-surface export, used as a value is refused with
  [`E2037`](./errors.md#e2037-function-name-used-as-a-value) (`1def5dde`, v0.10.3); see that
  entry for its limit.
- **Traits**: static traits (`trait` declarations and `impl Trait for Type`) are checked and lowered on the MLIR path;
  the native backend refuses them. `dyn Trait` is not a form of the language ([Types](./types.md#traits-and-generics)).
- **Slices**: a bounded call boundary for `&[T]` and `&mut [T]`
  ([Slice call implementation boundary](./types.md#slice-call-implementation-boundary)); byte-level work goes through
  the `std.string`/`std.vec` heap records and the byte-precise intrinsics.
- **Collections**: `Vec<T>`, `Map<K, V>` and `String` are container records that change in place
  ([Memory model](./memory.md#records-and-containers)); `std.map` is insert-only (no removal) — see
  [Standard Library](./stdlib.md#four-pure-mind-modules) for the precise shipped surface, which is smaller than a
  full container library.
- **Range `for` loops**: the grammar derives `for v in s..e { ... }` and `for v in s..=e { ... }`
  ([Loops](#loops)). Release 0.10.9 accepts `for i in 0..=3`: the MLIR image runs
  the four turns, and the native build refuses it with `native.inclusive_range` (probe `c_for_range_incl`). The
  reference interpreter evaluates `e` once and binds `v`
  fresh on each iteration. Since v0.10.3, compiled output follows it when the body re-declares
  `v` with `let` or a tuple `let`: the re-declaration shadows `v` from that statement to the end of
  the iteration and does not change the iteration count (`fe9854ec`, v0.10.3; Rust IR
  lowering, not the pure-MIND native path). Before `fe9854ec`, the compiler built such a loop to an
  executable that did not terminate; the behaviour of v0.10.2 for this shape is not established
  here. Known gap: an end bound that reads memory the body mutates through an index or field store is
  not detected, so compiled output can re-evaluate it on each iteration.
- **Assertions**: the forms of the language are in [Statement separators](#statement-separators). The reference also
  accepts `assert cond` with no `;`. That form and the parenthesised `assert(cond, "message")` each assert `cond`
  (parenthesised form: `487dd5c7`, v0.10.3);
  the message is kept as written between the quotes. With release 0.10.9 a false condition ends an executable of both
  backends with the message on the standard error stream and the exit status 77, and it fails the test under
  `mindc test`. Any other parenthesised tuple condition,
  such as `assert(cond, 9)` or a three-element tuple, is a parse error; the reference reports it
  with code `E1001`, which it uses for every parse error that has no dedicated code (there is no
  dedicated code for this case). The messages are
  `an assert's second operand must be a string message: ...` and
  `an assert condition must be one expression, not a tuple`. v0.10.1 and v0.10.2 parsed the
  parenthesised pair as one tuple condition, which is always truthy, so a compiled executable never
  aborted on it (earlier releases did not lower `assert`). The condition is typed `bool` by the
  [`core` module](./stdlib.md#core-module).
- **Imports and module-qualified references**: the normative rule is in
  [Module-qualified references](#module-qualified-references) above. Reference status
  (informative): the reference also accepts `import a.b as c;` and `use a.b as c` (`f2fc890d`,
  v0.10.3), registering both the alias and the last path segment as qualifiers; the `as`
  form is not in [`grammar-syntax.ebnf`](./grammar-syntax.ebnf). The reference `use` also accepts `::`
  between path segments, which this specification refuses ([Module level](#module-level)). A zero-argument
  `.sum()` or `.mean()` on a receiver named like an
  import is a module call, not a tensor reduction (`f2fc890d`).
