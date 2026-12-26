<!--
MIND Language Specification — Community Edition

Copyright 2025 STARGA Inc.
Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at:
    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Implemented RFCs

> **Status:** Stable
> **Last updated:** 2026-12-26

This page lists what has been accepted into the specification.

---

## Core v1.0 chapters

These areas are part of the Core v1.0 release. They have no separate RFC document. The numbers 0001 to 0008 in this
table are labels of this page only; they are not the numbers of the documents in `design/rfcs`.

| Label | Area | Spec chapter | Key features |
|-------|------|--------------|--------------|
| 0001 | Core IR instruction set | [ir.md](../../spec/v1.0/ir.md) | Constants, binary operations, reductions, shape, indexing, linear algebra, activations |
| 0002 | Broadcasting | [shapes.md](../../spec/v1.0/shapes.md) | Alignment from trailing dimensions, size-1 extension, E3001 |
| 0003 | Reverse-mode autodiff | [autodiff.md](../../spec/v1.0/autodiff.md) | VJP rules, gradient attribute, E5xxx |
| 0004 | Error catalog | [errors.md](../../spec/v1.0/errors.md) | E1xxx to E6xxx, stable codes |
| 0005 | Standard library | [stdlib.md](../../spec/v1.0/stdlib.md) | `core`, `math`, `tensor`, `diff`, `io` |
| 0006 | Conformance | [conformance.md](../../spec/v1.0/conformance.md) | Test format, CPU and GPU profiles |
| 0007 | FFI | [ffi.md](../../spec/v1.0/ffi.md) | C ABI, bindings, memory rules |
| 0008 | Versioning | [versioning.md](../../spec/v1.0/versioning.md) | SemVer, stability levels, deprecation |

---

## Accepted RFC documents

These documents are Accepted. Their header names the target version.

### RFC 0001: MindIR Compact (MIC)

**Document:** [0001-mindir-compact.md](../../design/rfcs/0001-mindir-compact.md)

Defines token-efficient IR serialization for Super Intelligence (SI) agents:
- Line-oriented format (one node per line)
- 4x token reduction vs JSON
- Deterministic canonicalization
- Security limits (input size, node count, shape dims)
- Thread-safe string interning with bounded capacity
- Lossless roundtrip: `parse(emit(ir)) == ir`

### RFC 0002: Mind Agent Protocol (MAP)

**Document:** [0002-ai-protocol.md](../../design/rfcs/0002-ai-protocol.md)

Defines a compiler-in-the-loop protocol for SI agents:
- Request-response protocol over stdin/stdout/TCP
- Structured diagnostics with fix suggestions
- Incremental patching (insert, delete, replace)
- Security modes (no_io, no_unsafe, pure_only)
- Poison-safe session management

### RFC 0022: Float-determinism enforcement

**Document:**
[0022-float-determinism-enforcement.md](https://github.com/star-ga/mind-spec/blob/main/design/rfcs/0022-float-determinism-enforcement.md)

Defines the enforcement of float determinism by the `fp.tier` key.

---

[Back to RFC Index](./index.md) | [Active Proposals](./active.md)
