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

# Evaluation Rules

This page is a short summary. The normative text is linked below.

A program is evaluated in one written order, from left to right, for every form. `&&` and `||` evaluate the right
operand only when the left operand does not decide the result. This order is part of the bit-identity of a build. See:

- [Evaluation order](../../spec/v1.0/language.md#evaluation-order)
- [The defined stop](../../spec/v1.0/memory.md#the-defined-stop)

---

[ Back to Spec Index](index.md)
