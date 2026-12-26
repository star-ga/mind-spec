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

# Control Flow

This page is a short summary. The normative text is in [Surface Language](spec/v1.0/language.md).

## If expressions

`if` is an expression. An `if` without `else` has the type `unit`.

```mind
fn sign(x: i64) -> i64 {
    let y = if x > 0 { 1 } else { -1 };
    return y;
}
```

## Loops

Core v1 has three loop forms ([Loops](spec/v1.0/language.md#loops)):

- `while c { ... }` runs while the condition holds.
- `for p in a..b { ... }` counts from `a` up to `b`, without `b`. `a..=b` includes `b`. `for p in e { ... }` reads the
  elements of an array, a container or a slice.
- `loop { ... }` runs until a `break`.

`break;` and `continue;` act on the innermost loop ([Loop exits](spec/v1.0/language.md#loop-exits)). `loop`, `break`
and `continue` are keywords.

```mind
fn count(n: i64) -> i64 {
    let mut total = 0;
    for i in 0..n {
        total += i;
    }
    while total > 100 {
        total -= 100;
    }
    loop {
        break;
    }
    return total;
}
```

## Match

`match` must cover every value of its operand. Every arm ends with `,`, the last one too
([Patterns and match](spec/v1.0/language.md#patterns-and-match)).

```mind
fn first(pair: (i64, i64)) -> i64 {
    let x = match pair {
        (a, _) => a,
    };
    return x;
}
```
