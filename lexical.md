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

# Lexical Structure

This page is a short summary. The normative rules are in [Lexical Structure](spec/v1.0/lexical.md) and the grammar
[`grammar-lexical.ebnf`](spec/v1.0/grammar-lexical.ebnf).

## 1. Source text

Source files are encoded as **UTF-8**. A line end is LF or CRLF. Some code points, such as the bidirectional control
characters, are forbidden everywhere ([Source text](spec/v1.0/lexical.md#source-text)).

## 2. Comments and whitespace

- Line comments begin with `//`. `///` documents the item or field that follows. `//!` documents the module.
- There is **no block comment**: `/*` is refused with `E1010`.

## 3. Identifiers

Identifiers are ASCII in Core v1:

```regex
[A-Za-z][A-Za-z0-9_]*|_[A-Za-z0-9_]+
```

A lone `_` is the wildcard and not a name.

## 4. Keywords

The reserved words are ([Keywords](spec/v1.0/lexical.md#keywords)):

```text
fn    let    type    struct    trait
if    else   match   while     for
return defer import  export    where
break continue true  false     mut
loop  assert pub
```

## 5. Literals

- **Integers:** `123`, `0xFF`, `0b101`, `0o17`, `1_000`. A literal has no sign and no type suffix.
- **Floats:** `3.14`, `1.0e-4`
- **Strings:** `"text"` on one line, and line strings that start with `\\`.
- **Booleans:** `true`, `false`
