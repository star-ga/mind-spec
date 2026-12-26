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

# Scoping & Binding

This page is a short summary. The normative text is linked below.

`let` makes a binding that is not mutable, and `let mut` makes a mutable one. A binding of a `let` holds from the end
of the statement to the end of its block. A later `let` of the same name is a new binding. A module has one namespace
for its items, and the order of the items has no meaning for the use of a name. See:

- [Bindings and assignment](../../spec/v1.0/language.md#bindings-and-assignment)
- [Items and modules](../../spec/v1.0/language.md#items-and-modules)

---

[ Back to Spec Index](index.md)
