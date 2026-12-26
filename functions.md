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

# Functions

Functions are the primary unit of code organization in MIND. This page is a short summary. The normative text is in
[Surface Language](spec/v1.0/language.md).

## Syntax

Functions are declared with the `fn` keyword. `pub` makes a function visible outside its module.

```mind
fn add(a: i32, b: i32) -> i32 {
    return a + b;
}
```

## Tail expression

The last expression of a block, with no semicolon, is the value of the block.

```mind
fn square(x: i32) -> i32 {
    x * x
}
```

## Entry function

An executable build needs one `main` with no parameter and the result type `i64` or `unit`
([Entry function](spec/v1.0/language.md#entry-function)).

## Closures and function values

Core v1 has one closure form, `let f = |n; x: i64| -> i64 { x + n };`
([Closure binding](spec/v1.0/language.md#closure-binding)). It has no function values.

## Foreign functions

External functions are declared in one form, the block `extern "C"`. A declaration has a name and a full signature,
and no body. It takes no `pub`, no type parameter and no variadic `...`
([Module level](spec/v1.0/language.md#module-level), [FFI](spec/v1.0/ffi.md#scope-and-stability)).

```mind
extern "C" {
    fn host_clock(kind: i64) -> i64;
}

fn now() -> i64 {
    return host_clock(0);
}
```

A call of an external function needs its symbol at the link. Without it the build MUST be refused. A silent stub is not
allowed: the attestation chain relies on every symbol being satisfied by a known implementation.

### Determinism semantics

External functions are NOT statically known to be bit-identical across runs or architectures. Programs that depend on
cross-architecture bit-identity for their outputs MUST keep the results of external calls out of any hashed preimage
(for example, the `result_hash` field of an attestation envelope). External results MAY flow into envelope wrappers
(timestamp slots, error frames, session identifiers) and into side-effecting paths (stdout, stderr, file I/O) without
violating bit-identity, provided that the hashed outputs of the program do not depend on them. Since v0.10.8 the
reference compiler labels the evidence of a program that calls a declared external function `nondeterministic`.
