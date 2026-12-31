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

# Type System (Normative)

The MIND type system enforces static correctness and enables efficient differentiation. This chapter
formalises type formation, typing judgements, inference constraints, and trait coherence. It aligns
with the reference notes in
[`star-ga/mind/docs/type-system.md`](https://github.com/star-ga/mind/blob/main/docs/type-system.md).

## Type formation

The following forms are part of the core language:

- **Primitive types**: the signed integer types `i8`, `i16`, `i32` and `i64`, the unsigned integer types `u8`, `u16`,
  `u32` and `u64`, `f32`, `f64`, `bool` and `unit` (`PrimitiveType` of [`grammar-syntax.ebnf`](./grammar-syntax.ebnf)).
  Each integer type has the same width on every substrate. `usize` and `isize` are not types: a platform width would
  give one program two sizes on two machines. They MUST be refused at check time with
  [`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner), and the message gives the fix `u64` or `i64`.
- **Composite types**: tuples `(T1, T2, ...)`, arrays `[T; n]`, and structs defined via `struct`. `(T,)` is the tuple
  type of one element. `(T)` is not a type and MUST be refused with `E1101`, and the message names `T` and `(T,)`:
  `let t: (i64) = (5,);` is refused. The unit type is written `unit` only; `()` is the unit value, and `fn f() -> ()`
  has no derivation.
- **Function types**: `fn(T1, ..., Tn) -> U` *(not in Core v1; specified for a later edition)*. An
  implementation MUST refuse one with [`E1105`](./errors.md#e1105-form-that-mind-writes-another-way). A type that starts
  with `(` is a tuple type, so `(i64) -> i64` is not a type.
- **Trait objects**: none. `dyn Trait` is not a type of the language: it has no derivation and MUST be refused with
  [`E1101`](./errors.md#e1101-unexpected-token) ([Traits and generics](#traits-and-generics)).
- **Differentiable wrappers**: `diff T` *(not in Core v1; see [Differentiable types](#differentiable-types))*.
- **Container types**: `Vec<T>`, the growable sequence (the vector record of `std.vec`), `Map<K, V>`, the map of
  `std.map`, and `String`. A value of one of them is a container record
  ([Memory model](./memory.md#records-and-containers)). The word "array" names the fixed array `[T; n]` only. An array
  literal gives a value of the type that its context expects: `[T; n]`, `Vec<T>` or `Tensor<D, S>`. With no expected
  type it is a `[T; n]`.
- **The string type**: `String`, the type of the module `std.string` of the
  [standard library](./stdlib.md#four-pure-mind-modules). Like every entity of the standard library, `String` is
  available without an import. A string literal has the type `String`, so `let s: String = "a";` is valid and
  `let n: i64 = "a";` MUST be refused at check time with [`E2001`](./errors.md#e2001-type-mismatch).

**Type names.** A scalar primitive type name is lower case, and every other predeclared type name is UpperCamel; a
type that the program declares has the name that the program gives it. A generic type always writes all its type
arguments: a type with too few or too many of them (`Option`, `Result<i64>`), the bare names `Vec` and `Map`, and the
names `array<T>`, `string` and `str` where the program declares no such type, MUST be refused at check time with
[`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner), and the message gives the rewrite (`Vec<T>`,
`Map<K, V>`, `String`). Until the reference implementation follows, it reads `array<T>` as `Vec<T>`. In Core v1 the type
arguments belong to the predeclared generic types `Option<T>`, `Result<T, E>`, `Vec<T>`, `Map<K, V>` and `Tensor<D, S>`.

> **Reference compiler 0.10.9.** The reference reads `string` as the name of the type of texts, as in
> `let v: string = "abc";`, and refuses a struct or an enum of the program with that name.

**Type aliases.** `type A = B;` makes `A` another name of the type `B`: the two names are one type at every place
where a type is written or compared. This holds through a chain of aliases (`type C = A;`), for a struct (`A { x: 1 }`),
for an enum (`A::V`), and for the result type of `main`. An alias that leads back to its own name (`type A = A;`, or
`type A = B;` with `type B = A;`) names no type and MUST be refused at check time with
[`E2002`](./errors.md#e2002-unresolved-name-or-qualified-owner).

Implementations MAY extend the set of primitive types but MUST document the extensions.

A struct holds itself when the type of one of its fields is the struct itself, or a type that holds a value of it:
an array type `[S; n]` of it (also of the length 0),
a tuple type with an element of it, `Option` or `Result` with it as a type
argument, or another struct or an enum whose fields or payloads hold it (`struct N { next: N, }`, or
`struct A { b: B, }` with `struct B { a: A, }`). A field of the type `Vec<S>` or `Map<K, S>` does not hold a value of
`S`, because a container is a reference ([Records and containers](./memory.md#records-and-containers)):
`struct N { kids: Vec<N>, }` is valid. A struct that holds itself has no size and MUST be refused at check
time with [`E2407`](./errors.md#e2407-struct-with-no-layout). This rule holds for every struct, with or without an
attribute, and in the same way for an enum, with the types of its payloads in the place of the field types:
`enum List { Nil, Cons(i64, List), }` is refused.

### The unit value

The type `unit` has one value. Its expression is `()` (`ParenExpression` with nothing between the parentheses, in
[`grammar-syntax.ebnf`](./grammar-syntax.ebnf)), and the type of `()` is `unit`. A loop has the type `unit`
and the value `()` ([Loops](./language.md#loops)). Where the context expects
a type other than `unit` (an annotation, a parameter, a result type, an operand), `()` MUST be refused at check
time with [`E2001`](./errors.md#e2001-type-mismatch): `let n: i64 = ();` is refused.

### Canonical NaN

`f32` and `f64` are the IEEE 754 binary32 and binary64 formats. Each has one canonical NaN: the quiet NaN
with the sign bit 0 and all payload bits 0 except the quiet bit.

| Type | Bit pattern of the canonical NaN |
|------|----------------------------------|
| `f32` | `0x7FC00000` |
| `f64` | `0x7FF8000000000000` |

A NaN whose bits can be seen MUST have the canonical bits of its type, on every substrate and whatever operation made
it, also when it was made from bits with a payload. The bits of a NaN can be seen in these places and in no other:

- the bits of a floating-point value read as an integer;
- a store to memory;
- an argument or a result of a call to or from a function outside the program;
- a cast between `f32` and `f64`;
- the output of `print`;
- a hash.

Inside a computation the bits of a NaN are free, so an implementation MAY remove `x * 1.0`.

> **Compiler integration update, released in v0.10.3 (informative).** The reference
> compiler source at `4fd65cfb` refuses an `iN` or `uN` annotation with `N`
> greater than 64 (`i128`, `u128`, `i256`, ...) during checking. The refusal covers
> `let` annotations, parameters, return types, `as` casts, `const` and extern
> `const` types, type-alias targets, struct fields, enum payloads, extern function
> signatures, closure and trait-method signatures, and the same annotations
> nested inside generic, tuple, array, reference and pointer types. Widths up to
> 64 (for example `u8`, `i16`, `u32`, `i64` and `u64`) still check, and tensor
> dtype strings are outside this check. Before this change such annotations were
> accepted outside extern function signatures, whose C-ABI check already refused
> them, and (as the commit records for a `let` binding) their values were computed
> in 64 bits. The check does not depend on a cargo feature. The compiler test
> `wide_integer_types` exercises the `let`, parameter and return positions; the
> other positions go through the same validation walk and have no dedicated
> control. This check refuses only widths greater than 64 that fit in 32 bits;
> an unrecognised width of 64 bits or less (for example `i24`) is not refused by
> this check and is not computed at its written width. The published v0.10.2
> artifact does not have this check.

## Typing judgements

Typing rules are written using natural deduction. The primary judgement Γ ⊢ e : T reads “under
context Γ, expression e has type T”. Implementations MUST reject programs that violate any
applicable rule. Selected core rules include:

- **Variable**: if x : T ∈ Γ then Γ ⊢ x : T.
- **Let binding**: if Γ ⊢ e1 : T1 and Γ, x : T1 ⊢ e2 : T2 then Γ ⊢ let x = e1 in e2 : T2.
- **Function abstraction** *(not in Core v1)*: if Γ, x1 : T1, ..., xn : Tn ⊢ e : U then Γ ⊢ fn(x1 : T1, ..., xn : Tn) -> U { e } : fn(T1, ..., Tn) -> U.

### Fixed-array literal cardinality

The repeat form `[v; n]` (`ArrayExpression`) is an array literal of `n` equal elements: `v` is evaluated once, and
each element is its value. It takes the type that its context expects, as the literal that lists the elements does:
`let xs: Vec<i64> = [7; 4];` makes a `Vec` of four elements, and `let t: Tensor<i64, [2, 3]> = [[0; 3]; 2];` is a
[tensor literal](./shapes.md#tensor-literals), in which `[0; 3]` is a row and no value of its own. `n` is an integer
literal or the name of a `const` of the type `i64`. A `v` whose type is or holds, at any depth, a container type or a
struct type, such as a fixed array of structs, MUST be refused with [`E2001`](./errors.md#e2001-type-mismatch),
because the copies would share a record; every other `v`, such as a fixed array or a tuple of numbers, is valid.

An array literal whose expected type ([Type of a literal](#type-of-a-literal))
is `[T; n]` MUST contain exactly `n` elements. This rule applies at every
lexical depth, including function, branch, and loop bodies. Parentheses around
the literal do not change its cardinality. When `T` is itself a fixed-array
type, each nested array literal MUST satisfy its corresponding extent.

A cardinality mismatch, also of a nested literal and also when the nested
literals have different lengths, MUST be refused at check time with
[`E2001`](./errors.md#e2001-type-mismatch);
[`E3010`](./errors.md#e3010-invalid-shape-in-literal) is for tensor literals only. The diagnostic
MUST identify the literal and report both the required and actual element
counts; execution failure at a later call site is not an adequate substitute.

The length `n` of a fixed array type `[T; n]` is the extent of its one axis; it is an integer literal or the name of a
`const` of the type `i64` (`ArrayLength`). Another name, such as a parameter, a size of the function or a `const` of
another type, MUST be refused at check time with [`E2001`](./errors.md#e2001-type-mismatch), here and as the count of
a repeat form: with `const N: i32 = 3;`, `[i64; N]` and `[4; N]` are refused. A length of 0 is valid. A literal has no
sign ([Literals](./lexical.md#literals)), so `[i64; -1]` has no derivation and MUST be refused with `E1101`, and a
`const` whose value is negative, as a length or as the count of a repeat form, MUST be refused at check time with
[`E3006`](./errors.md#e3006-negative-dimension). This code comes before `E2001` and `E3010` for the count of the
elements. This rule concerns literal cardinality; nonliteral initializers remain subject to the ordinary type
compatibility rules.

**Implementation coverage (informative, released in v0.10.3).** Compiler commit
`c4c7b034` applies the cardinality check, and an element-type
check, to the value supplied for a struct-literal field whose declared type is
exactly `[i64; N]` (an array literal, or a non-literal value of known type;
module-local type aliases resolved). The checker reports `E2001` during checking
when:

- the literal does not have `N` elements;
- an element has a type known not to be `i64`, for example a float literal, a
  bool literal or a comparison or logical result, a record value, a call whose
  lexically nearest declaration returns a known type other than `i64`, a `for`
  range variable (typed `i32` by this check) used without `as i64`, or a local
  or parameter of another known type;
- a non-literal value has a known type other than `[i64; N]`.

An `if`/`else` expression or a block inside an element is checked branch by
branch through its tail, so a known-bad branch is not hidden by an unknown
sibling. The same commit also rejects, with `E2001`, a float literal reached
through an `if`/`else` branch or block tail of a fixed-array return whose
element type is an integer type. Fields whose element type is not `i64` are not
checked by this pass, a struct declared in another source has no schema for it,
and a fact the checker cannot prove (an unresolved identifier or a method call,
for example) is deferred rather than rejected. The refusal of an element that
[changes to `i64` without a cast](#implicit-change-of-a-number-type), such as an
`i32`, is a gap of the reference. The pass runs in builds with the
`std-surface` feature, which the reference compiler enables by default. The
compiler controls are its `fixed_array_return_lengths` tests.

The published v0.10.2 artifact does not have this coverage.

A comprehensive derivation catalogue is maintained in the implementation notes
([informative](https://github.com/star-ga/mind/blob/main/docs/type-system.md)).

## Record identity and fixed-array values

A value of a user-defined struct type denotes a record with identity. A new
struct literal creates a new record. Binding, assigning, passing or returning
an existing record value MUST preserve its identity; none of these operations
implicitly clones its fields. A field mutation through one reference MUST be
visible through other references to that record. Rebinding a variable changes
which record that variable denotes; it does not replace the record seen by
other references.

A fixed array `[T; n]` is a value container. Binding, assigning, passing,
returning, slicing or reading a fixed-array field copies the array's element values.
Replacing an element in the copy MUST NOT replace the corresponding element
in the original container. When `T` is a struct type, each element value is a
record reference: copying the container preserves those record identities,
not recursive copies of the records. Mutating a referenced record is therefore
visible through both containers. The same element-value rule applies at each
fixed-array nesting level that an implementation supports. A `for` loop over a
place makes no copy ([Loops](./language.md#loops)).

A tuple is a value container in the same way: binding, assigning, passing or returning a tuple copies its element
values, and a record that is an element stays the same record. After `let a = (1, 2); let mut b = a; b.0 = 9;`, the
value of `a.0` is 1.

These rules distinguish the two operations below:

| Operation | Required observable behavior |
|---|---|
| Pass record `r` to a function that mutates one of its fields | The caller sees the field mutation through `r`. |
| Copy fixed array `a` to `b`, then replace `b[0]` | The element value stored in `a[0]` is unchanged. |
| Copy a fixed array of records, then mutate a record reached through the copy | Both arrays still refer to that mutated record. |
| Bind `c` to record `b`, then assign `c.xs[0]` where `xs` is a fixed-array field | The update is visible through `b.xs[0]`, because `b` and `c` denote one record. |
| Read `b.xs` into a separate fixed-array variable, then replace an element in that variable | The element stored in the record's `xs` field is unchanged. |

Record identity is a language property, not a numerical machine address.
Physical handles MAY implement references, but their carrier width MUST NOT
substitute for the record's semantic type. A backend MUST NOT serialize a
machine address as a canonical language-level identity. These rules do not add
an implicit record-to-integer conversion, prescribe record equality, or extend
permission to mutate through a restricted reference.

### Implementation coverage

The compiler source at
[`143bdd8f`](https://github.com/star-ga/mind/commit/143bdd8f8f85d0bb82e82d88cce0d0725c1998f5)
retains caller-visible record mutation and value-copy fixed-array containers
on its Rust/MLIR shared-library path. The
[`aggregate_const_run` controls](https://github.com/star-ga/mind/blob/143bdd8f8f85d0bb82e82d88cce0d0725c1998f5/tests/aggregate_const_run.rs)
execute record parameters and fixed arrays of record references. Declared
fixed-array returns now preserve the record element type for direct and local
receiver field reads, including aliases resolved in the defining module.
An unrelated caller alias cannot reinterpret an imported return. Conflicting
imported return schemas refuse before linking. Executing controls cover these
paths in
[`fixed_array_struct_field_run`](https://github.com/star-ga/mind/blob/143bdd8f8f85d0bb82e82d88cce0d0725c1998f5/tests/fixed_array_struct_field_run.rs)
and
[`cross_module_field_access_run`](https://github.com/star-ga/mind/blob/143bdd8f8f85d0bb82e82d88cce0d0725c1998f5/tests/cross_module_field_access_run.rs).
This source coverage is not evidence of pure-MIND native-ELF support.

[Compiler PR #263](https://github.com/star-ga/mind/pull/263), merged at
[`1833f095`](https://github.com/star-ga/mind/commit/1833f095ce74b966287f27932c92733529c08b53),
extends reference record-field fixed arrays to `i8`, `u8`, `i16` and `u16`.
Executing shared-artifact controls preserve element width and signedness and
neighboring fields (`aa56de24`), and exactly-once receiver/index/right-hand-side
evaluation (`5a4e4b02`). Known non-integer values, such as floats, and known
opaque handles assigned to narrow elements are refused with
[`E2036`](./errors.md#e2036-non-integer-value-stored-into-a-narrow-integer-element)
(`0a8b34a5`), rather than truncated; an opaque handle would otherwise become an
address-dependent value. The eight-byte cell stride is this reference backend's
layout, not a new language-level layout mandate.

The pure-MIND native emitter has a separate, emitter-level, read-only slice for
record fields of type `[i64; N]` and `[u8; N]` with `N` from 1 to 4096 (a
capability bound of that emitter, not a language limit). The `i64` form landed
in `c4c7b034` and the `u8` form in `9b23e3fe`. The slice admits construction
from a direct array literal, whole-field reads and bounds-checked indexed
reads. Indexed write-back through the field, aliases, non-literal construction,
other element widths, aggregate cells and multi-module ownership are refused. The
slice is reachable only through the emitter's self-test entry, which takes a
caller-supplied trace hash. The emitter's other entry, which computes its own
canonical trace hash, returned no artifact for the `direct.mind` fixture, and the
standalone bootstrap also refuses that fixture; the canonical mic@3 trace path's
layout precondition fails closed for every record that has a fixed-array field
(`f7bba8c6` for field reads, `a80b67ea` for construction), so the slice is not
reachable through that path. The slice is therefore not native-profile support,
not standalone-compiler support. The commits named here are in the v0.10.3
tag and not in v0.10.2.

Struct-owned fixed arrays of records remain unsupported: checking may succeed,
but shared-library emission refuses with `E6009` and leaves no artifact.
Interpreter field mutation is also explicitly unsupported. A backend that
cannot implement an operation under the identity and value rules MUST refuse
it; it MUST NOT silently choose deep-copy semantics, ignore a mutation, or
report a passing test that omitted the mutation. Cross-backend coverage remains
limited to the operations independently verified on each backend.

## Type inference

Implementations MUST support bidirectional type inference:

- Expressions without annotations are checked by propagating expected types from their context.
- When inference fails, diagnostics MUST include the expression span and the conflicting types.
- In a call of a function the arguments alone, the receiver included, decide the type parameters; the type that the
  place of the call expects takes no part. A literal argument for a type parameter, alone or in an expression made of
  literals only, takes its type from another argument, such as a name, a call or a cast ([Type of a
  literal](#type-of-a-literal)): with an `i32` `a`, `max(a, 4)` and `max(3 as i32, 4)` are an `i32`. Two literal
  arguments give each other no type: each has its default type, `i64` or `f64`. So `max(3, 4)` is an `i64` at every
  place: `a + max(3, 4)` MUST be refused at check time with
  [`E2004`](./errors.md#e2004-dtype-mismatch-in-binary-operation), `let b: i32 = max(3, 4);` with
  [`E2001`](./errors.md#e2001-type-mismatch), and `max(3, 4.0)` with `E2004`. The same holds for a function of the
  program where an implementation provides type parameters as an extension: beside `fn id<T>(x: T) -> T { return x; }`
  the call `id(3)` is an `i64`, and `id(3 as u8)` is a `u8`. Three things have a rule of their own: the constructor
  functions `zeros`, `ones`, `full` and `eye` ([Construction](./stdlib.md#construction)), the key type of `map_new()`
  ([Four pure-MIND modules](./stdlib.md#four-pure-mind-modules)), and a variant with a payload, which is no call of a
  function: `let r: Result<i64, String> = Ok(4);` is valid. When the arguments leave a type parameter open, the call
  MUST be refused with [`E2003`](./errors.md#e2003-cannot-infer-type), because a call of a function has no
  type-argument list ([Field access and method calls](./language.md#field-access-and-method-calls)).

Where no context gives a type argument of `None`, `Ok(1)`, `Err("m")` or `[]`, it comes from another value of the same
`if`, `match` or array literal, or from the first later assignment to the binding, in the order of the source, that
gives it: `let mut o = None; o = Some(1);` gives `o` the type `Option<i64>`. When none of these gives it, as for
`let o = None;` alone, the source MUST be refused at check time with [`E2003`](./errors.md#e2003-cannot-infer-type).

Inference relies on unification with occurs checks. Implementations SHOULD emit informative error
messages when inference requires additional annotations.

### Type of a literal

A context expects a type in each place that [Implicit change of a number type](#implicit-change-of-a-number-type)
lists, and in these: every other argument whose parameter type is known, an argument for the same type parameter as
one that is no literal (`max(x, 0.0)`), the other operand of a binary operator that is not a shift, the other bound of
a `for` range, another value of the same `if` or `match`, another element of the same array literal, and the operand
of a cast when the operand is a floating-point literal and the target type is a floating-point type (rule 5). In each
of these places the same place inside a tuple, an array or a variant expects a type too: with a `p` of the type
`(i32, i32)` the literals of `p == (1, 2)` are `i32`, and with an `o` of the type `Option<i32>` so is the literal of
`o == Some(4)`. When both operands of an arithmetic or a bit operator other than a shift are literals or are made of
literals only, each of them expects the type that the place of the operator expects, and so does the operand of a
unary `-` or `~`: in `let x: i32 = 1 + 2;` the sum is an `i32`, and with an `i32` `k`, `k * (60 * 60)` is valid. Two
such operands of a comparison, and two literals at one place inside its operands, give each other no type, and a
literal to which no other place gives a type has its default type: `1 == 1.0`, and `(x, 1) == (3, 1.0)` with an `i64`
`x`, MUST be refused at check time with [`E2004`](./errors.md#e2004-dtype-mismatch-in-binary-operation). An integer
step `+`, `-`, `*` or `/` of an expression made of literals only whose value is outside the range of its type MUST be
refused at check time with [`E2408`](./errors.md#e2408-literal-out-of-range): `let x: u8 = 200 + 100;` and
`let x: u8 = 200 + 100 - 100;` are refused, and `let m: u8 = ~0;` is 255. A unary `-` on an operand of a signed
type that is not one literal (rule 3) is the step `0 - e`, so `let m: i8 = -(-128);` is refused too; on an operand of an
unsigned type it is [`E2005`](./errors.md#e2005-invalid-dtype-for-operation). A division by a literal zero is not
refused where the source needs no [constant expression](./language.md#module-level): `let x = 7 / 0;` makes the [defined
stop](./memory.md#the-defined-stop). The two operands of a shift give each other no type. A left operand that is a
literal or is made of literals only expects the type that the place of the shift expects; every other left operand
keeps its type. The count expects no type, so a literal count is an `i64`. With a `u8` `c` of the value 9, `1 << c`
with no expected type is an `i64` with the value 512, and in `let m: u8 = 1 << c;` it is a `u8` with the value 2.

1. An integer literal takes the integer type that its context expects. With no expected type, it has the type
   `i64`: in `let a = 5;` the type of `a` is `i64`.
2. A floating-point literal takes the floating-point type that its context expects. With no expected type, it has
   the type `f64`: in `let c = 1.5;` the type of `c` is `f64`.
3. An integer literal whose value is outside the range of its type, and a floating-point literal whose value,
   rounded to its type to the nearest value with ties to even, is greater in magnitude than the largest finite
   value of that type, MUST be refused at check time with [`E2408`](./errors.md#e2408-literal-out-of-range):
   `let b: i32 = 3000000000;` is refused. The value of a literal is the value of its token
   ([Literals](./lexical.md#literals)). A literal has no sign; a unary `-` applied to a literal, with parentheses or
   without, is checked as one negative value: `let m: i32 = -2147483648;` is valid, and
   `let m: i32 = -2147483649;` and `let a: u8 = -1;` are refused with `E2408`.
4. An integer literal where a floating-point type is expected, and a floating-point literal where an integer type is
   expected, MUST be refused at check time with [`E2001`](./errors.md#e2001-type-mismatch): `let y: f64 = 1;` and
   `let z: i64 = 1.5;` are refused.
5. A floating-point literal that is the operand of `as` with a floating-point target type takes the target type and
   is rounded once to it: `1.5 as f32` is the `f32` value nearest to 1.5. Every other literal operand of `as` has its
   default type, `i64` for an integer literal and `f64` for a floating-point literal, and the
   [cast table](./language.md#casts) gives the value: `4294967297 as i32` is 1, `2.9 as i64` is 2, and
   `1.0e30 as i32` is 2147483647. Rules 3 and 4 apply to that default type, not to the target type of the cast.

> **Reference compiler 0.10.9.** The reference does not yet refuse a literal outside the range of a written integer
> type, or a calculation of literals whose value is outside it: the place keeps the low bits of the width (`300` and
> `200 + 100` in a `u8` are 44, `-1` is 255), with a warning, and release 0.11 refuses it. A constant with a written type
> is judged by its value: `const BIG: i64 = 300;` in a `u8` is `E2001`; without a written type, `const BIG = 300;`, the
> place keeps the low bits, with a warning, until release 0.11. A decimal literal above the largest `i64` is refused
> with `E2408` where the program computes with it and no type is written for it.

### Implicit change of a number type

A value of one number type may stand where another number type is expected only when the expected type holds every value
of its type. The table is the complete list of these changes.

| Type of the value | Expected type |
|-------------------|---------------|
| `i8` | `i16`, `i32`, `i64` |
| `i16` | `i32`, `i64` |
| `i32` | `i64` |
| `u8` | `u16`, `u32`, `u64`, `i16`, `i32`, `i64` |
| `u16` | `u32`, `u64`, `i32`, `i64` |
| `u32` | `u64`, `i64` |
| `f32` | `f64` |

The change is allowed at each of these places: the value of an annotated `let` or `const`, an argument of a call whose
parameter has a number type in the signature and not a type parameter (`max(a, b)` with two number types is refused
with [`E2004`](./errors.md#e2004-dtype-mismatch-in-binary-operation)), the element that `push` or `set` gives to a container, the operand of `return` and the tail
of the body, a field of a record literal, the right operand of `=`, and an element of an array or tuple literal or the
payload of a variant when the type of that element or payload is written. Its value is the value of the
[cast](./language.md#casts) `e as T`. When an `if`, a `match` or a block stands at one of these places, the rule applies
to each value that it can give.

At these places every other change between two number types needs `as` and MUST be refused at check time with
[`E2001`](./errors.md#e2001-type-mismatch), and the message names both types. Where the trigger of a narrower code fits
([`E2026`](./errors.md#e2026-numeric-scalar-used-as-a-known-struct),
[`E2032`](./errors.md#e2032-unsupported-slice-call-abi),
[`E2036`](./errors.md#e2036-non-integer-value-stored-into-a-narrow-integer-element),
[`E2408`](./errors.md#e2408-literal-out-of-range)), that code holds. This covers a narrower type, another
sign at one width, `u64` to `i64`, a signed type to an unsigned one, an integer to a floating-point type (also `i32`
to `f64`, which holds every value), a floating-point type to an integer, and `f64` to `f32`: for an `x` of the type
`i64`, `let y: i32 = x;` is refused and `let y: i32 = x as i32;` is valid. An operator is not one of these places
([Operand and condition types](./language.md#operand-and-condition-types)) and works at the width of its operands, a
shift at that of its left operand ([Integer arithmetic](./language.md#integer-arithmetic)), and a type that contains a
number type does not change with it: a `Vec<i32>` is not a `Vec<i64>`.

At every other place, such as a `let` with no type, two number types among the values that an `if` or a `match` can
give, or among the elements of an array literal, also at one place inside them, MUST be refused at check time with
[`E2001`](./errors.md#e2001-type-mismatch), because the whole has one type: with an `i32` `a` and an `i64` `b`,
`let y = if c { a } else { b };`, `if c { Some(a) } else { Some(b) }`, `[a, b]` and `[[a], [b]]`. In
`if c { a } else { 1 }` the 1 is an `i32` ([Type of a literal](#type-of-a-literal)).

> **Reference compiler 0.10.9.** The reference refuses with `E2001` an integer that goes into a place with a written
> type when the type of the place does not hold each value of the type of the integer and has another width. It does
> not yet refuse these; each one is a warning, and release 0.11 refuses the first two:
>
> - a value of the same width and the other sign, such as `u64` into `i64` (`sign_change`);
> - a value of a `let` without a written type, of the counter of a `for` with no written bound, or of arithmetic on
>   them, into a narrower place (`narrowing`);
> - a length into a smaller place (`narrowing`).
>
> A length (`v.len()`, `vec_len(v)`) goes into a `u64` or `usize` place without a cast. A list, a map or a set at a
> place that takes an `i64` is read as the address of its memory, with the warning `value_change`, and release 0.11
> refuses it; where a `print` writes that number, it is refused with `E2001`.

### Struct literal bindings

A literal of a declared struct denotes that struct, including when its local
binding omits an annotation. Integer field initializers such as `0` MUST NOT
turn the aggregate binding into an `i32` scalar. Replacing a mutable binding
with a value of the same struct type MUST NOT produce an integer-narrowing
diagnostic merely because the replacement comes from a function.

The declared field widths govern field values: a field and a scalar assignment
follow [Implicit change of a number type](#implicit-change-of-a-number-type), so
an `i64` value for an `i32` field is refused with [`E2001`](./errors.md#e2001-type-mismatch). The
replacement of a known struct binding with a numeric scalar MUST be refused with
[`E2026`](./errors.md#e2026-numeric-scalar-used-as-a-known-struct), the narrower
code, and not with `E2001`. A fresh lexical binding shadows the
previous binding to the end of the scope of the fresh one
([Bindings and assignment](./language.md#bindings-and-assignment)) and does not inherit its struct identity.

Implementation status: released in v0.10.3 (compiler `24897697`). The regression exercises
check/build agreement, full-width values and deterministic shared-library
emission. It does not promote full structural type inference or native-ELF
coverage beyond the independently verified backend subset.

### Core IR integration

The type checker participates directly in Core IR construction:

- **Symbol tables** feed module inputs. Each declared value is materialised as an `Input` instruction
  carrying its resolved tensor type so that the IR verifier can enforce the single-definition rule.
- **Shape validation** rejects tensors with a negative extent; an extent of 0 is valid
  ([Index bounds](./ir.md#index-bounds)). Scalars (rank-0) are exempt and remain represented with an empty shape.
- **Operation typing** mirrors the IR instruction set. For arithmetic operations the operands MUST
  share a dtype. A plain operator or an elementwise function such as `max` on two tensors needs
  one shape, and a scalar operand extends to the shape of the
  tensor operand; a dotted operator follows the broadcasting rules in [Shapes](./shapes.md#broadcasting)
  ([Tensor operators and broadcasting](./language.md#tensor-operators-and-broadcasting)). Batched `MatMul` operations additionally broadcast leading dimensions and enforce
  that the contracting dimension matches.
- **Verification before emission**: translators are expected to reject programs with unknown dtypes,
  incompatible shapes, or undeclared symbols before emitting IR. This aligns the surface-language
  diagnostics with the invariants described in [Core IR](./ir.md#verification).

## Module-qualified type ownership

> **Compiler integration update, released in v0.10.3.** The project-module source
> implementation resolves qualified imported types and enum
> variants as described here, and compiler commit `1def5dde` adds the
> bare-headed enum variant resolution described below. The published v0.10.2
> artifact does not have them.

For a manifest project, the defining source module owns each enum, struct, and type alias. A qualifier MUST resolve to
the current module or to exactly one imported module, and a type referenced from another module MUST be `pub` in that
owner ([Visibility](./language.md#visibility)). A qualified type is Core v1, because the
members of a module are reached through its name. An enum variant path `E::A` is Core v1 too (`NamePath` and
`VariantPattern`), and `enum` is a Core v1 item ([Module level](./language.md#module-level), DN-56). A qualified type
is written with its import qualifier, the last segment
of the import path (`defs.Color` after `import nested.defs;`), as a qualified reference is
([Module-qualified references](./language.md#module-qualified-references)). The rule applies recursively in reference,
fixed-array, tuple, generic-argument, raw-pointer, and external-function type positions. Same-named types in different
modules remain distinct.

An unknown, unimported, not `pub`, or ambiguous owner MUST be refused with
`E2002` during both checking and artifact-producing builds. A refused build
MUST leave no artifact.

This clarifies the owner rule above for bare-headed enum variant paths. In a
manifest project, a bare-headed enum variant path whose enum is not
declared in the current module (`Table::Raw`, or the same head in a
pattern) resolves through that module's imports. When exactly one import exports
a type of that name and that type is an enum, its module is the owner, and the
value, payload-constructor and pattern spellings all denote the
owner's variant. A type declared in the current module keeps lexical
precedence. A bare-headed `Enum::Variant` value or pattern MUST be refused
with `E2002` during checking and artifact-producing builds, and a refused build
MUST leave no artifact, when its head names an enum declared by another project
module and (a) no import exports a type of that name, (b) several imports export
one, or (c) the single imported enum does not declare the variant.

**Implementation coverage (informative, released in v0.10.3).** Compiler commit
`1def5dde` implements this resolution, and the refusal with the gaps listed
below, for manifest projects in builds with the `cross-module-imports` feature,
which is not a default feature; a build without it does not perform them. The
resolution matters most when several project modules declare an enum of the same
name, because the reference keys each such enum by its owner. The reference
locates the diagnostic at the path, or at the match arm for a pattern.

Implementation gap: the reference check inspects a bare `Enum::Variant` used as a plain value and in patterns, including
payload patterns. It does not inspect a payload-constructor call such as `Table::Text(9)` or a struct-variant literal
(`Table::Text { ... }`), and the name resolver accepts any `::`-qualified callee and does not resolve a struct-literal
name, so checking reports no `E2002` for those spellings on another module's enum; no compiler control records what a
build then does with them. The parser rewrites `Table.Raw` (a spelling that this specification does not define) to
`Table::Raw` only when the enum is visible to the module (this specification refuses the dot spelling after a type
with `E2002`, [Module level](./language.md#module-level)), so for the dot spelling the check refuses an unknown variant
of an imported enum but not an unimported or ambiguous enum.

Coverage: the compiler control `cross_module_enum_variant_lowering` builds a
four-module project with colliding enum names and runs it when the MLIR
toolchain produces an artifact. It refuses the not-imported and unknown-variant
cases through both `mindc check` and `mindc build`, with no artifact left, and
the ambiguous case through `mindc check` only. Its refusal cases use
`::`-spelled value paths; no dedicated control asserts a refusal reported at a
pattern. The control is compiled only with the `mlir-build` and
`cross-module-imports` features on a unix host.

A module block `module m { ... }` is an extension: in Core v1 one file is one module
([Module level](./language.md#module-level)). Where an implementation provides it, the block is a module of its own,
with its own namespace and its own visibility: `m` owns the enums, structs and type aliases that the block declares,
and the rules of this section hold for `m.Mode` as for a type of an imported module.

The executable coverage of this integration (v0.10.3) is the compiler-side
`qualified_enum_run` test together with the parser and single-source refusal
controls in `parse_match_and_ref`.

## Slice call implementation boundary

> **Compiler integration update, released in v0.10.3.** The `std-surface` source
> implementation defines a bounded `Vec<T>`-to-slice call
> ABI. This describes the integration that ships in v0.10.3; the published
> v0.10.2 artifact does not have it.

The slice types `&[T]` and `&mut [T]` are an extension: the Core v1 grammar does not derive
them, and the rules of this section hold for an implementation that provides them.
A compatible `Vec<T>` value or array literal MAY be passed to `&[T]` or
`&mut [T]` parameters. Both use the existing `std.vec` Option-C vector
handle layout, an opaque handle to the `[addr, len, cap]` record. A mutable
slice parameter accepts a `Vec<T>` value or a mutable slice value; a
read-only parameter also accepts a mutable slice value. An argument is compatible and
proven when its static type is `Vec<T>` or a slice type with the element type `T` of the
parameter, whatever expression made the value, or when it is an array literal whose elements
have the type `T` or change to it without a cast. Read-only slices
permit indexing, the method `s.get(i)`, which gives the element `i` with the same refusal and the same
[defined stop](./memory.md#the-defined-stop) as `s[i]`, the method `s.len()`, which
gives the length, and a `for` loop over the elements (`for x in xs { }`). Mutable slices add indexed
assignment and `set`; ownership operations such as `push`, `free`, and
capacity access are unavailable through either slice form. A parameter of the
type `&mut [T]` gives the right to store through it with no `let mut`. The place that the
caller passes to it MUST have a root that is declared with `let mut`, or be a mutable slice.
A container whose root is not declared with `let mut` MUST be refused as this argument with
[`E2402`](./errors.md#e2402-invalid-target-of-a-change); an array literal makes a new container and needs no
`let mut`. Inferred aliases
retain their slice capabilities across branches, loop iterations, and loop
transfers, including `break` and `continue` paths.

The compiler MUST refuse an unproven or incompatible call-boundary layout
with `E2032` before artifact emission. This includes an unsupported element
form, an explicit slice-typed local binding, for a slice parameter a scalar, map or opaque integer
argument or an incompatible `Vec<T>` value or array literal, and a slice or `Vec<T>` result that is not
proven on every required path. Each element type `T` is
allowed in the language; an implementation that does not provide slices of an element
type MUST refuse them with `E2032`. Opaque integer and map
handles cannot establish slice provenance merely by annotation.

Capability erasure, read-only mutation, a read-only slice passed to a `&mut [T]`
parameter, `push`, `free` and capacity access through a slice, borrowed values passed to non-slice
parameters, borrowed values returned through non-slice returns, and
slice-containing struct fields MUST produce `E2033`. A declared slice return
may preserve a compatible slice capability. General lifetime and
alias-exclusivity analysis remains outside this implementation. These limits
are separate from the general byte-slice design in [Future Extensions](./future-extensions.md#systems-programming-primitives).

A `Vec<T>` value is a container record: `push` changes the record in place and returns the handle that it
received. Where a push may stand, and when it needs a `let mut` root, is in
[Changing a container](./memory.md#changing-a-container).

`set` has a different result contract: it updates existing storage and returns
a scalar status. Consequently `xs.set(index, value)` is valid as a statement
for an owned `Vec<T>` or a mutable slice, while `xs = xs.set(index, value)` cannot
replace an owned `Vec<T>` and MUST be refused with `E2032`. Neither read-only nor
mutable borrowed slices provide `push`; attempts MUST be refused with `E2033`.

The executable coverage of this integration (v0.10.3) is the compiler-side
`slice_call_abi_run` and `lowering_refusal_diagnostics_run` tests; they are not
yet shipped conformance artifacts.

## Traits and generics

> **Implementation status (v0.10.x, honest boundary).** The rules in this section specify the
> *full* v1.0 type system; they are **only partly implemented** in the reference implementation's
> executable subset. Shipped today: generics limited to **functions with type parameters over scalar
> types** (a bounded slice — release 0.10.9 takes one, two and three type parameters; no generic containers, no trait
> bounds). The checker reads `trait` declarations and `impl Trait for Type` blocks, the MLIR path lowers
> a call of their methods to a direct call, and the native backend refuses them. **Not shipped:**
> closures beyond [one form](./language.md#bindings-and-assignment) and first-class function values. See
> [Future Extensions](./future-extensions.md#deferred-core-language-features) for the roadmap.

Static traits are part of Core v1: a `trait` declares method signatures, `impl T for S { ... }`
(`ImplDeclaration` of [`grammar-syntax.ebnf`](./grammar-syntax.ebnf)) gives their bodies for the type `S`, and
`p.get()` calls the function `get` that the type of the receiver `p` selects at check time
([Field access and method calls](./language.md#field-access-and-method-calls)). There are no trait objects:
`dyn Trait` is not a form of the language.

- An `impl` block MUST give every method that its `trait` declares
  ([`E2707`](./errors.md#e2707-trait-method-missing-from-an-impl)) and no other method
  ([`E2703`](./errors.md#e2703-method-that-the-trait-does-not-declare)).
- A function of an `impl` block MUST have the parameter types and the result type of its signature in the `trait`, else
  it MUST be refused at check time with [`E2001`](./errors.md#e2001-type-mismatch). The first parameter is the receiver
  and has the type `S` of `impl T for S`, whatever type the signature names there. A signature in a `trait` with no
  parameter, `trait T { fn get() -> i64; }`, MUST be refused at check time with
  [`E1105`](./errors.md#e1105-form-that-mind-writes-another-way).
- Trait implementations MUST be coherent: for any type and trait pair there MUST be at most one implementation in the
  program, whatever module holds it.
- Two traits, or a trait and the [standard library](./stdlib.md), MUST NOT give one type a method of the same name: the
  later `impl`, not the call, MUST be refused at check time with
  [`E2705`](./errors.md#e2705-method-that-two-traits-give-to-one-type). Two blocks in two modules have no order, and the
  program MUST be refused with the same code.
- A trait bound of a type parameter is written in the type-parameter list only (`<T: Bound>`, `TypeParameter` of
  [`grammar-syntax.ebnf`](./grammar-syntax.ebnf)). There is no `where` clause: `where` is a reserved word that no rule
  spells, so `fn f<T>(x: T) -> T where T: Numeric` has no derivation.
- A type parameter of a function has no derivation: an implementation that does not provide it as an extension MUST
  refuse `fn f<T: Get>(x: T) { }` with [`E1101`](./errors.md#e1101-unexpected-token), whatever the bound is. The sizes
  of a function are part of Core v1 and stand in square brackets
  ([Sizes of a function](./shapes.md#sizes-of-a-function)).
- A method call gives a generic method its type arguments with `e.m::<A>(x)` (`MemberOperator`)
  *(not in Core v1)*.

The name of a trait in an `impl` block resolves as every other name does. A method call needs no trait in scope: the
functions of an `impl` block are methods of its type in every module ([Visibility](./language.md#visibility)). The
reference implementation uses a Rust-level trait-based plugin architecture internally for backend selection; this is
an implementation detail, not a MIND-language trait feature.

## Differentiable types

`diff T` is not part of Core v1 (`DifferentiableType` is marked "NOT IN CORE v1" in
[`grammar-syntax.ebnf`](./grammar-syntax.ebnf)). An implementation that does not document it as an extension MUST
refuse it with [`E1105`](./errors.md#e1105-form-that-mind-writes-another-way), and the message names the
attribute `#[grad(g, p)]`, which writes a gradient in Core v1 ([Attributes](./language.md#attributes)). The rest of
this section is written for a later edition.

The `diff T` wrapper marks values that participate in automatic differentiation. `T` is a floating-point type or a
tensor of one; `diff` before another type, as in `diff i64`, MUST be refused at check time with
[`E5005`](./errors.md#e5005-non-differentiable-input). Implementations
MUST track primal and tangent components as described in [Automatic differentiation](./autodiff.md).
Values of type `diff T` MAY be passed where `T` is expected only when an implicit projection rule is
available; otherwise an explicit conversion is required.

## Type soundness

The canonical proof of progress and preservation is maintained alongside the reference compiler
(informative). Implementations SHOULD aim to keep diagnostic examples synced with the canonical
proof obligations.
