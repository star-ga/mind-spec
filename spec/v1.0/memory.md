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

# Memory Model (Normative)

This chapter says what a value of a container type denotes, when the storage of a container is released, which functions
use raw memory, how long an address is valid, and how a failed check of the standard library stops a program. A value of
a struct type denotes a record with identity ([Record identity](./types.md#record-identity-and-fixed-array-values)); a
container follows the same rule.

## Records and containers

The container types are `Vec<T>`, the growable sequence, which is the type of the vector record of `std.vec`,
`Map<K, V>`, the map of `std.map`, and `String`
([Four pure-MIND modules](./stdlib.md#four-pure-mind-modules)). A value of a container type denotes a container
record with identity, as a value of a struct type does. An array literal where a `Vec<T>` is expected, a string
literal, and a library function that makes a container (`vec_new`, `map_new`, `string_new`) create a new record, and so
does a slice `xs[a:b]` of a `Vec<T>`.
Binding, assigning, passing and returning keep the record; none of them copies the elements. After `let mut y: P = x;`
with a struct `P`, a write to `y.a` is seen through `x`
([Record identity](./types.md#record-identity-and-fixed-array-values)).

`push`, the insert function of a map and the string push functions change the record in place, and a change through one
reference is visible through every other reference to that record. A library function that changes a container and
returns a container returns the handle that it received (`vec_push`, `map_insert`, `string_push_byte`,
`string_push_str`, `string_push_i64`). Each evaluation of a string literal creates a new string record; an implementation
MAY share one read-only record when no change can reach it. A function that gives a part of a string
(`string_slice_from`) creates a new record with a copy of the bytes.

On a value `xs` of type `Vec<T>`, `xs[i]` is the element `i`, counted from 0, and `xs.push(v)` appends the value `v` of
type `T` to the record and has the value `xs`. `xs.set(i, v)` replaces the element `i` with the value `v` of type `T`.
An index outside the container, also the `i` of `xs.set(i, v)` and of `xs.get(i)`, is the case of
[Index bounds](./ir.md#index-bounds). An index or a slice bound that is outside its axis MUST be refused at check time
with [`E3011`](./errors.md#e3011-index-outside-its-axis) exactly when it is an integer literal alone or after a unary
`-` ([Literals](./lexical.md#literals)), with or without parentheses around it (one pair or more), or, for a slice
bound, any constant expression, and it is negative or the type gives the extent of the axis as a number; every other
index or slice bound that is outside its axis makes the [defined stop](#the-defined-stop) at run time with
[`E6001`](./errors.md#e6001-out-of-bounds-index), and an implementation refuses no other index or slice bound at check
time for its value. So `xs[-1]`, `xs.get(-1)` and `xs.set(-1, 1)` are refused on every container, and `xs[5]` on a
`Vec<i64>` of two elements makes the defined stop. A slice bound and a slice step in a source are constant expressions
([Indexing a tensor](./shapes.md#indexing-a-tensor)). A slice of a fixed array or of a `Vec<T>` is a copy ([Tuple
index](./language.md#tuple-index)).

A slice parameter (`&[T]` or `&mut [T]`,
[Slice call implementation boundary](./types.md#slice-call-implementation-boundary)) is an extension: the Core v1
grammar does not derive it. Where an implementation provides it, a container that is passed to it, as in `g(xs)`, is
not copied: the slice refers to the container record. After a push through another reference it shows the grown
container, and it never shows released storage.

## Changing a container

A method call that changes a container (`xs.push(v)`, `xs.set(i, v)`) is a change of the place `xs`
([Bindings and assignment](./language.md#bindings-and-assignment)). The receiver must be a place whose root name is
declared with `let mut`, as for an assignment; otherwise the call MUST be refused at check time with
[`E2402`](./errors.md#e2402-invalid-target-of-a-change). A parameter is not mutable: a function calls such a method on a
container that it receives through a binding such as `let mut w = p;`. Only a parameter of the type `&mut [T]` gives the
right to store by itself ([Slice call implementation boundary](./types.md#slice-call-implementation-boundary)). The
rule binds methods and assignments. A library function that changes a container (`vec_push(p, 1)`) takes the container
and gives it back, and its argument needs no `let mut`. A `push` stands as a statement, also as the
tail of a block of the type `unit`, or in the update
`xs = xs.push(v)` of the same place; any other use MUST be refused at check time with
[`E2300`](./errors.md#e2300-collection-mutation-in-expression-position): after `let mut xs: Vec<i64> = [1];`, the
statement `let ys = xs.push(2);` is refused, and so is
`xs.push(1).push(2);`, for its first `push` only. These rules follow the type of the receiver; a method of the same name
on a value that is not a container is not affected.

**Note (informative).** A later edition of this specification can refuse a use of the name `p` after `vec_push(p, 1)`. A
program that goes on with the container that the function gives back is not affected.

When a container needs more storage, the implementation moves the elements to new storage and releases the old
storage if the implementation allocated it. After that, no container handle shows the old storage. A function that
releases a container explicitly (`vec_free`) is a [raw memory function](#raw-memory-functions), because other
references to the record can still exist. A use of a container after its explicit release is an error of the
program, as a read or a write through an address that is not valid ([Address validity](#address-validity)).

## Raw memory

An address is an `i64` value that a raw memory function gives or takes. A **raw memory function** is a function that
the list of [raw memory functions](#raw-memory-functions) names, or a function declared with `#[raw_memory]`. An
implementation that adds pointer types or the tag `unsafe fn` to the `extern` block as an extension treats an external
function with a pointer type in its signature, or with that tag, as a raw memory function. A call of a raw memory function, and a
[region block](#region-blocks), is a **raw memory use**.

A call of a raw memory function is allowed only in the body of a function declared with `#[raw_memory]` or
`#[raw_memory(sealed)]`, or in a function of the standard library. A region block is allowed only in the body of a
function declared with `#[raw_memory]` or `#[raw_memory(sealed)]`; a function of the standard library also needs the
attribute for a region block ([Region blocks](#region-blocks)). Any other raw memory use MUST be refused at check time
with [`E2501`](./errors.md#e2501-raw-memory-use-outside-a-raw-memory-function), except in the body of a function whose
attribute `raw_memory` `E2502` refuses (below).

`#[raw_memory(sealed)]` states that no parameter and no result of the function carries an address and that the
function keeps no address after it returns. A call of a sealed function is not a raw memory use. An implementation
does not check this statement.

The attribute `raw_memory` stands only directly before a function declaration and takes no argument or the one
argument `sealed` ([Attributes](./language.md#attributes)). Any other use of the attribute `raw_memory`, before
another item or with another argument, MUST be refused at check time with
[`E2502`](./errors.md#e2502-invalid-attribute). A function whose attribute `raw_memory` `E2502` refuses gets no
`E2501`: a raw memory use in its body, a call or a region block, is not refused with `E2501`, and the source gets
the one code `E2502`.

In a raw memory function the program keeps the [address rules](#address-validity). An implementation does not have
to detect a read or a write through an address that is not valid, and this specification gives the value of such a
read no meaning.

## Address validity

An address that a function gives for the storage of a buffer (`vec_addr`, `string_addr`, `map_keys_addr`,
`map_vals_addr`, `vec_zeroed`) is valid until the next operation that can grow, shrink or release that buffer. An
address from `__mind_alloc` or `__mind_realloc` is valid until it is passed to `__mind_free` or `__mind_realloc`. A
read or a write through an address that is not valid, and a read of memory that the program did not write after the
allocation, is an error of the program. `__mind_realloc` keeps the old bytes up to the smaller of the two sizes, and
a byte that the program wrote stays written. An implementation does not have to detect it, and this specification gives
the value of such a read no meaning.

Determinism rule: an implementation MAY return different concrete addresses across runs, but a program that keeps
the address rules above and the rules of [Records and containers](#records-and-containers) MUST observe the same
logical behaviour byte-for-byte given identical inputs. The rule makes no statement about a program that breaks an
address rule.

## Raw memory functions

These functions of the standard library and intrinsics of the lowering ([MLIR lowering](./mlir-lowering.md)) take or
give an address, or release the storage of a container. Each is a raw memory function: a call of one is allowed only in
a function declared with `#[raw_memory]` or `#[raw_memory(sealed)]`, or in a function of the standard library.

| Function | Takes or gives |
| --- | --- |
| `__mind_alloc`, `__mind_realloc` | give an address (`__mind_realloc` also takes one) |
| `__mind_free` | takes an address and frees its region |
| `__mind_load_i8`, `__mind_load_i16`, `__mind_load_i32`, `__mind_load_i64` | take an address |
| `__mind_store_i8`, `__mind_store_i16`, `__mind_store_i32`, `__mind_store_i64` | take an address |
| `__mind_read`, `__mind_write` | take the address of a buffer |
| `__mind_group_bank_i64`, `__mind_group_acc32_i64`, `__mind_group_accrows_i64` | take addresses and write memory |
| `vec_addr`, `string_addr`, `map_keys_addr`, `map_vals_addr`, `vec_zeroed` | give the address of a buffer |
| `vec_free` | releases the storage of a container, which other references to the record can still reach |
| `print_bytes`, `eprint_bytes`, `read_stdin_bytes`, `file_read`, `file_write` | take the address of a buffer |

An intrinsic that an implementation adds beyond this specification and that takes or gives an address is a raw
memory function too, for example `__mind_open`, which takes the address of a path, and `__mind_argv`, which gives an
address.

## Region blocks

A region block (`region { ... }`) releases, at its end, the storage that was allocated in it, while references to that
storage can still exist. The Core v1 grammar does not derive it; an implementation MAY provide it as an extension. A
region block is a raw memory use: it stands only in the body of a function declared with `#[raw_memory]` or
`#[raw_memory(sealed)]`, and a function of the standard library also needs the attribute for it. Where a statement can
start, the name `region` directly followed by `{` is a region block; in the body of a function without that attribute it
MUST be refused at check time with [`E2501`](./errors.md#e2501-raw-memory-use-outside-a-raw-memory-function), by every
implementation, also one that does not provide region blocks, except in a function whose attribute `raw_memory`
`E2502` refuses ([Raw memory](#raw-memory)).

## Library functions that check

A function of the standard library that is not a raw memory function is safe for every argument: no argument makes
it read or write memory outside the storage that its containers own. An index function (`vec_get`, `vec_set`,
`string_get_byte`, `map_key_at`, `map_value_at`) MUST make the [defined stop](#the-defined-stop) when the index is
not less than the length of the container or is negative, with
[`E6001`](./errors.md#e6001-out-of-bounds-index). A form of an index function that does not check the index has its
own name and is declared with `#[raw_memory]`; this specification names no such form.

For an argument outside its range, a function of the standard library that is not a raw memory function gives the
result that its description states: `string_slice_from` takes a `start` below 0 as 0, and `string_push_byte` appends
the low 8 bits of `b`. The description is the entry in [Standard Library](./stdlib.md) or, for a function that has no
entry there, the comment before its declaration in the source of the standard library. Where the description states no
result, the function MUST make the defined stop; it MUST NOT clamp the argument or cut it to its low bits.

## The defined stop

The defined stop is how a program ends when it calls `panic` or `unreachable`, and when a check of the language or of
the standard library fails at run time: an index function outside its container, an argument outside the range of a
library function whose description states no result for it
([Library functions that check](#library-functions-that-check)), an index or a slice bound outside its axis
([Index bounds](./ir.md#index-bounds)), a `for` loop that reaches an element that is no longer there
([Loops](./language.md#loops)), a negative dimension that is known only at run time
([Index bounds](./ir.md#index-bounds)), a tensor whose shape is known only at run time and is too large
([The tensor type](./shapes.md#the-tensor-type)), two dimensions or two counts of elements that differ, an axis of
`squeeze` that is not 1 or a marker of a `reshape` that cannot be computed, each in a check at run time ([Dimensions
known only at run time](./shapes.md#dimensions-known-only-at-run-time)), a reduction with no value over an empty axis
([Empty axes](./ir.md#empty-axes)), an integer division or remainder by zero ([Integer division and
remainder](./language.md#integer-division-and-remainder)), `unwrap` or `expect` on a `None` or an `Err`, and a false
`assert` ([Control flow and assertions](./stdlib.md#control-flow-and-assertions)). At the defined stop the program ends
at the failed check: no later step of the program and no [`defer`](./language.md#defer) runs, and `main` returns no
value. The implementation writes a diagnostic with the source location and, where the check has a code, that code. The
process ends with the exit status 79 when the cause is an integer division or remainder by zero, and with 77 for every
other cause, the same on every substrate. The stop is at the same step of the program on every substrate.
