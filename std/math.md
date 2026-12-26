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

# Math Library

The math functions are available without an import. The normative list, with derivatives and special cases, is in
[Standard Library](../spec/v1.0/stdlib.md#math-module). This page is a short summary.

| Group | Functions |
|-------|-----------|
| Basic arithmetic | `abs`, `neg`, `min`, `max` |
| Exponential and logarithmic | `exp`, `log`, `log2`, `log10`, `sqrt`, `pow` |
| Trigonometric | `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2` |
| Hyperbolic | `sinh`, `cosh`, `tanh` |
| Rounding | `floor`, `ceil`, `round` |

`sqrt` follows IEEE 754: the result is NaN if x < 0. A number can also call a function as a method: `x.max(y)` is
`max(x, y)`. The [numeric precision](../spec/v1.0/stdlib.md#numeric-precision) section states which results are
bit-exact and which have a tolerance.

```mind
fn hypotenuse(a: f64, b: f64) -> f64 {
    return sqrt(a * a + b * b);
}
```
