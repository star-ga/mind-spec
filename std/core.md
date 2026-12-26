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

# Core Library

The `core` functions and types are available without an import. The normative list is in
[Standard Library](../spec/v1.0/stdlib.md#core-module). This page is a short summary.

- Types: `unit`, `bool`, the integer and floating-point types, `Option<T>` (`Some`, `None`) and `Result<T, E>`
  (`Ok`, `Err`).
- Assertions: `assert c;` and `assert c, "message";`. A false condition makes the
  [defined stop](../spec/v1.0/memory.md#the-defined-stop).
- `panic(message)` and `unreachable()` make the defined stop and do not return.
- Methods of `Option` and `Result`: `is_some`, `is_none`, `is_ok`, `is_err`, `unwrap`, `expect`, `unwrap_or`.

## IO

`print`, `println`, `eprint`, `eprintln` and `debug` are functions of the
[`io` module](../spec/v1.0/stdlib.md#io-module). Since v0.10.8 the reference compiler needs no import for `print`,
`println`, `eprint` and `eprintln`.

MIND has no macros. A form such as `println!("x")` or `panic!("x")` is not part of the language
([Macros](../spec/v1.0/language.md#macros-are-not-part-of-the-language-informative)).
