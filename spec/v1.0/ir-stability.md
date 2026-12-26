# IR Stability — `mic@1` Textual Form

> **Status:** stable (mind-spec v1.0, ratified by mindc 0.2.5; extended with the
> pure-MIND `__mind_*` intrinsic ABI in mindc 0.4.2, RFC 0005; evidence-chain
> attestation in mindc 0.7.x, RFC 0016; binary IRModule + MAP epilogue in
> mindc 0.7.x, RFC 0021 steps 1–3).
> **Surface:** `mic@1` text format + `IRModule` data shape (the canonical
> data shape both `mic@2/2.1` compact and `mic@3` binary serialise).
> **Reference implementation:** `mind/src/ir/mod.rs` and `mind/src/ir/compact/`.

## Why this is normative

mindc 0.2.5 promotes the public IR layer to the **stable runtime contract**
between the surface compiler and downstream consumers. Before 0.2.5,
runtimes (notably `mind-runtime`) re-parsed embedded MIND source on every
invocation, which made the surface parser a runtime hot path across the
12+ planned backends (CPU, CUDA, Metal, ROCm, WebGPU, WebNN, ARM, TPU,
NPU, LPU, DPU, FPGA, Quantum). The IR layer breaks that coupling.

## Implementations MUST provide

Any implementation claiming mind-spec v1.0 conformance MUST:

1. Accept `mic@1` text input through a `load(bytes) -> IRModule` entry
   point semantically equivalent to `libmind::ir::load`.
2. Emit `mic@1` text output through a deterministic `save(module) -> String`
   entry point semantically equivalent to `libmind::ir::save`. The
   `save → load → save` round-trip MUST be a fixed point.
3. Honour the `IRModule.instrs` ordering as significant (no implicit
   reordering before verification).

## Format detection

`mic@1` is the canonical text format with explicit node IDs.  The compact
and binary forms are alternative serialisations standardised separately
under `spec/v1.0/mic/` and `spec/mic/`:

| Form     | Header bytes | Data shape       | Stability surface                                       |
|----------|--------------|------------------|---------------------------------------------------------|
| `mic@1`  | `mic@1\n`    | `IRModule`       | this document                                           |
| `mic@2`  | `mic@2\n`    | `Graph` (compat) | `spec/mic/mic2-spec.md`, deferred per RFC 0021          |
| `mic@2.1`| `mic@2.1\n`  | `Graph` + MAP    | `spec/mic/mic2.1-spec.md` (RFC 0014 — MAP carrier)      |
| `mic@3`  | `MIC3` magic | `IRModule` (binary) | [What `trace_hash` covers](#what-trace_hash-covers-and-what-a-reader-checks) + compiler RFC 0021 (`mind/docs/rfcs/0021-canonical-ir-unification.md`; steps 1–4 shipped, 5–6 in progress) |

Per RFC 0021, `mic@3` is the **canonical binary serialisation of the
`IRModule` data shape** that `mic@1` text serialises today; the two are
round-trip equivalent.  `mic@2.x` is preserved as a back-compat lane and
will be demoted to `mind-model@2` (a separate model-graph artifact, not
an IR contract) once RFC 0021 step 5 lands.

The header `mic@1\n` MUST appear as the first non-whitespace bytes of any
`mic@1` document.

## Evidence-chain attestation (mindc 0.7.x, RFC 0016 + RFC 0021 step 2)

An `IRModule` may carry an **evidence-chain attestation** — a Metadata-
Attachment-Pair (MAP) epilogue with the RFC 0021 emit set
`evidence_chain.{determinism,schema,substrate,toolchain,trace_hash[,parent]}`
([schema number](#schema-number))
and the shipped kind key `evidence_chain.trace_hash_kind`.  The MAP attaches to `mic@2.1`
compact IR via the MAP-carrier extension (RFC 0014) and to `mic@3` binary
IR via the trailing `0x4D` sentinel epilogue (RFC 0021 step 2).

The `trace_hash` is `trace_hash = SHA-256(canonical mic@3 bytes)` — the
**full-fidelity binary `IRModule`** (RFC 0016 GAP-1, mindc commit `db5cb76`;
re-anchored 2026-05-31 after a collision audit found `mic@1` text can drop
function-body semantics, two semantically-different programs could share a
`mic@1`-text hash — `mic@3` binary commits the full `IRModule`; this
supersedes the original GAP-1 `mic@1`-text rule).  This makes `mic@3` the
load-bearing anchor for the entire attestation surface.  Implementations
claiming evidence-chain emission MUST honour this `mic@3` anchor; hashing on
the `mic@1` textual form or the `mic@2.x` binary form is non-conformant.

## What `trace_hash` covers and what a reader checks

This section states what `mindc` 0.10.8 writes and what its `verify` command checks.

### Bytes

- An artifact is a **body**, then an optional **MAP epilogue**. Nothing follows.
- The body starts with the four bytes `MIC3` and one version byte: `0x02` (base),
  `0x03` (the module has scoped value-type tables) or `0x05` (the module holds a
  string constant). The body grammar is in compiler RFC 0021 and
  `mind/src/ir/compact/v3/`; this specification does not restate it.
- The epilogue starts with the byte `0x4D`, then a ULEB128 entry count, then the
  entries in ascending order of their key bytes. One entry is: ULEB128 key length,
  key, one value tag, value. Tag `0x00` is a string and tag `0x02` is bytes, each as
  ULEB128 length then the bytes. Tag `0x01` is an integer, as ULEB128 of its zigzag
  form. Each ULEB128 number uses the shortest form.

### Hash input

`trace_hash` is SHA-256 of the **body bytes**: from the first byte of `MIC3` to the
end of the body. The body ends where the decoder of the body grammar stops. A reader
does not search for the byte `0x4D`: a body holds that value too, and `MIC3` starts
with it. No entry of the epilogue is in the input. The hash has no key.

### Checks of a reader

1. Decode one body and the optional epilogue, encode both again, and refuse the
   artifact unless the result equals its bytes. A trailing byte, a duplicate key and an
   unknown `evidence_chain.*` or `signature.*` key are refused.
2. Refuse a body that is not SSA well-formed.
3. Require `evidence_chain.substrate`, `toolchain` (strings), `determinism`
   (`deterministic` or `nondeterministic`), `schema` (integer, see below),
   `trace_hash` (32 bytes) and `trace_hash_kind` (`mic3-bytes`). `evidence_chain.parent` and
   `evidence_chain.origins` are optional. `mindc` writes `origins` since 0.10.8: it names the
   functions that the body calls and does not hold.
4. Compute SHA-256 of the body and compare it with `evidence_chain.trace_hash`.
5. Derive determinism and the floating-point mode from the body, not from the entries.
6. Apply the signature rules of [`security.md`](./security.md).

### Schema number

`evidence_chain.schema` is `2` when `toolchain` has the form `<version>+<id>`, else `1`.
`<version>` is 1 to 32 bytes of `[0-9A-Za-z.-]` that start with a digit. `<id>` is
40 lowercase hexadecimal digits, with or without `-dirty`, or the word `unknown`.

### What a pass means

With no signature and no pinned key, a pass means **structurally intact, origin not
shown**: the body fits the hash that travels with it. A party that changes the body can
store a new hash that fits the new body. `substrate`, `toolchain`, `parent` and
application keys are not checked. To know that a file is the expected one, compare
`trace_hash` with a value that you got by another path, or require a signature of a
pinned key. Vectors: [`vectors/evidence/`](./vectors/evidence/README.md).

## Bench-gate discipline

The reference MIND implementation's CI bench gate measures the T1 frontend
(`cargo bench --bench compiler --no-default-features`) for
`small_matmul`, `medium_mlp`, and `large_network` against the frozen
correctness floor `.bench-baseline-2026-06-01-correctness.txt`. It applies a
one-sided **+10% regression threshold**: any speedup passes, while a
trustworthy result above the threshold is a decision-triggering regression.
Criterion spread above **12%** is inconclusive, and the canonical pipeline
must provide all three present, trustworthy fixture comparisons. This is a
no-regression guard; it does not establish or require a speedup objective.
The comparator supports an optional separately published champion reference,
but the current workflow supplies only the correctness floor.


This describes the reference implementation's CI policy; it is not a
performance-conformance requirement for other implementations.

## See also

- `mind/docs/ir-stability.md` — implementation-side contract.
- `spec/v1.0/versioning.md` — overall stability policy.
- `spec/v1.0/conformance.md` — test corpus.
- `spec/mic/mic2-spec.md`, `spec/mic/mic2.1-spec.md`, `spec/mic/micb-spec.md`
  — the alternative compact / binary serialisations.
- `mind/docs/rfcs/0016-…` — evidence-chain emission Phase A/B.
- `mind/docs/rfcs/0021-canonical-ir-unification.md` — the mic@3 design
  decision + mic@2.x → mind-model@2 demotion plan.
