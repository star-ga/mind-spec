# Documentation Status

> **Last Updated:** 2026-12-31 · edition Core v1.0, specification text [1.7.1](docs/changelog.md) · tracking compiler **v0.10.9** (2026-12-31; reference implementation at [`star-ga/mind`](https://github.com/star-ga/mind)); the compiler changes that earlier revisions of this page listed as pending release are part of v0.10.3 (2026-11-18), and the 2026-10-07 owner rulings are part of specification 1.7.0 ([changelog](docs/changelog.md)).
>
> **Backend architecture (pivot 2026-06-24):** The **native-ELF backend** (the pure-MIND emitter in `examples/mindc_mind`; the Rust `src/native` prototype was frozen as fixtures and deleted 2026-07-01, see below) is the normative self-host target — determinism-by-construction (the native ELF is a pure function of the source image it is given: the user sources plus the fixed seed standard library). The **MLIR-text backend** is a downstream-interchange and exotic-chip-reach backend; it is not the self-host path but is not dropped. "Target any chip" is implemented via a pluggable backend trait with commercial backends in `mind-runtime`. Since v0.10.3 the native-ELF backend is the default backend of `mindc build`; `--backend mlir` or `[build] backend = "mlir"` selects the MLIR backend.
>
> **Self-host status (v0.10.0, verified 2026-06-25):** The pure-MIND compiler front-end (`examples/mindc_mind/main.mind`) reproduces byte-for-byte against the Rust reference: (a) the `mic@1` IR-text bootstrap fixed point, (b) the `mic@3` canonical-binary-IR flip (CI gate `mic3_flip_smoke.py` 7/7), and (c) the **native x86-64/ELF emit of the entire seeded module** (21 stdlib modules + `main.mind`, 1 055 777 B) — the native-ELF self-host fixed point is closed. The G2 differential corpus (67 MATCH / 0 DIVERGE / 0 MIND_UNSUPPORTED / 12 RUST_ONLY) proves the front-end handles enum/extern/module/use/const/bare-expr constructs. **Update (2026-07-01):** both remaining items are now closed. The pure-MIND front-end self-computes the 32-byte `ir_trace_hash` PT_NOTE byte-identically at full scale (zero Rust-oracle bytes fed anywhere in the loop, the no-feed rung in `self_host_native_elf_smoke.py`), and the now-fully-redundant Rust `src/native` backend (2441 lines) has been deleted, after freezing its current output as permanent test fixtures (`examples/mindc_mind/testdata/native_elf_oracle/`). **Honest scope:** this means the **bootstrap/front-end self-hosts** — it does NOT mean the toolchain is Rust-independent. Full-chain Rust-independence of the whole toolchain (the Rust host driver, `mindc build`/`test` orchestration, and remaining Rust compiler phases) is roadmap.
>
> **Tensor status (measured with v0.10.9):** Dense tensor literals and elementwise operators on them build and run inside a function with `--backend mlir` (commits 9f807bd, cb43c90); [`examples/basics/integer_tensor.mind`](examples/basics/integer_tensor.mind) is such a program. A function with a tensor in its result type passes the type check, and a build refuses it by name with `lower::non_i64_return`; int/Q16 results are byte-identical across the proven CPU substrates (cross_substrate 12/12); scalar `f32`/`f64` arithmetic (+ − × ÷ √) runs on the strict no-FMA path bit-exact, run-to-run bit-identical, and verified byte-identical across x86_64 (AVX2) + ARM64 (NEON) on real hardware (CPU measured); GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026); cross-substrate byte-identity for `f32`/`f64` vector reductions is roadmap. Deterministic tensor intrinsics (`zeros`, `ones`, `matmul`, `softmax`, `transpose`, `randn`), inter-function tensor-arg calls and tensor results of a function are Phase 11 roadmap. v0.9.0 landed narrow-int (`i32`/`u32`/`bool`) lowering in every context with cross-substrate shift-count determinism; v0.10.0 added running `f64` enum-payload fields and multi-field enum-payload variants (see [CHANGELOG](https://github.com/star-ga/mind/blob/main/CHANGELOG.md)). v0.8.0/v0.8.1 achieve byte-exact front-end compilation across the 66-fixture gap corpus (a fuzz sweep of arbitrary programs, not just `main.mind`), with **0 wrong-bytes** (the cardinal never-a-silent-miscompile invariant) and **0 fail-closed**; CI-gated by `mic3_flip_smoke.py` and `gap_corpus_smoke.py` (FLOOR 66/66). Release gate `#306` cleared (the `std.string`/`std.sha256`/`std.toml` byte-precise-store migration + keystone re-bless). The v0.7.1 execution surface still holds: high-level `std-surface` is the shipped default — ten desugaring "bricks", each keystone-verified 7/7 across substrates (integer/literal match, enum-discriminant match, `Option`/payload match, string literals, struct field-write, nested-struct + borrow field access, method-as-field accessors `s.len()`, and method-with-args UFCS `v.push(x)` → `vec_push(v, x)`); cross-substrate Q16.16 byte-identity preserved; unpromoted constructs (by-value tuple/aggregate returns, `region { }` interior) re-gated behind `std-surface-experimental` and fail loud by default; `--no-default-features` restores low-level-only subset. Prior v0.7.0 work: Mindcraft RFC 0007 fully shipped; RFC 0008 all 7/7 phases; RFC 0010 Phases A/B/C + J-A/J-B; RFC 0011 Phase A; RFC 0012 tensor-native syntax; 13 stdlib modules. See [`star-ga/mind CHANGELOG`](https://github.com/star-ga/mind/blob/main/CHANGELOG.md) for full per-version record.

> **Crypto & protocol primitives status (v0.10.x, updated 2026-11-23):** the reference implementation ships pure-MIND, RFC/NIST-KAT-verified primitive modules: AES-128-GCM, ChaCha20-Poly1305, SHA-256, SHA-512 / SHA-384, HKDF, Keccak/SHA-3+SHAKE (FIPS 202), X25519, RSA-PSS-SHA256 (verify), ECDSA-P256 (verify), ML-KEM-768 (FIPS 203, post-quantum), X25519MLKEM768 (hybrid key exchange), X.509/DER parse+verify (with ECDSA P-384 verify) and server-chain path validation against a caller-supplied anchor set (`x509_verify_server_chain`, v0.10.3), TLS 1.3 key schedule / record layer / Finished MAC / handshake-crypto orchestration (validated by RFC 8448 trace replay), a bounded TLS 1.3 client, HPACK (RFC 7541, decode-only), and HTTP/2 framing (RFC 9113). The reference implementation also ships `std.https` (v0.10.3: authenticated HTTPS GET and POST for `mindc build` executables on Linux). It is not a KAT-verified primitive: a call is a world read, and the determinism veto refuses it without `--allow-nondeterministic`. **Honest scope:** `std.https` authenticates the chain against the system CA bundle; the server profile is TLS 1.3 with an RSA-2048 leaf and an `rsa_pss_rsae_sha256` CertificateVerify; **revocation (CRL, OCSP) is not checked**; redirects are not followed. The other modules are a verified primitive library. Correctness-first: KAT-bit-exact and deterministic (`std.https` excepted), with no constant-time/side-channel claim and no performance claim. Revocation checking, HPACK encoding, AES-256-GCM, Ed25519 and ML-DSA in `std`, and HTTP/3+QUIC are not provided. Normative scope statement: [`spec/v1.0/stdlib.md`](spec/v1.0/stdlib.md#cryptographic--protocol-primitive-modules-informative--implementation-status).
>
> **Evidence-chain status:** the chain is **emitted/embedded and hash-anchored (tamper-evident) by default**; opt-in evidence signing, including **ML-DSA-87 AND SLH-DSA-SHAKE-256s**, is **shipped** — additive and optional, **opt-in via a key-seed env var, never signed-by-default** (unsigned artifacts stay byte-identical; `mindc verify --signer-pubkey` pins an allowlist and then fails closed on an unknown/absent signer). Required Linux CI executes two hybrid-signing controls ([compiler PR #262](https://github.com/star-ga/mind/pull/262), merged at [`9e12e603`](https://github.com/star-ga/mind/commit/9e12e603d30f242b776c3dae670acf63917c77f0)). The [normative release policy](spec/v1.0/security.md#cryptographic-integrity) now requires the exact authorized hybrid pair and a signed descriptor binding the external archive with SHA-512; it replaces the former PGP/minisign requirement. **Operational release signing remains open:** production custody/trust configuration, signed release manifests, and independent release replay are not established by those test keys. Existing archive-plus-checksum releases are not signed releases. Never describe artifacts as a "signed-by-default evidence chain".
>
> **Array-parameter + performance status (2026-08-22; released in v0.10.3):** a function taking a fixed array parameter (`fn dot(a: [i64; N], b: [i64; N]) -> i64 { … a[i] … }`) now compiles to a `cdylib` — a `[T; N]` parameter lowers to the same `tensor<NxT>` MLIR boundary a `Tensor` annotation uses (bufferize → memref C-ABI), instead of failing lowering with *"missing type information … array load base"*. Rank-1, scalar element; additive (previously errored, so self-host `main.mind` bytes are unchanged, keystone 7/7). This unblocks the head-to-head performance shape (`axpy`/`dot`/`gemv`) against C. **Honest performance framing:** on int8 GEMM the deterministic kernel is **~2.02× a single-core OpenBLAS f32 reference, byte-exact** (the SOTA number); vs a *naïve* `clang -O3` loop (no hand-blocking — what `-O3` gives) it is byte-identical output at a large margin. Cite the OpenBLAS figure for the "state-of-the-art" claim and the clang figure only with the "naïve loop" qualifier; there is no `-ffast-math` comparison claim (determinism forbids float reassociation) and no general-code speed claim yet. The wedge C cannot give at any `-O` level: byte-identical output across CPU (AVX2) + ARM64 (NEON) (CPU measured). GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026).

This status page provides a quick view of the readiness of key documentation areas within the MIND specification. Use it to coordinate work, plan reviews, and spot sections that still need expansion.

## Core v1 Specification

The formal Core v1 specification documents are located in `spec/v1.0/`. See [`overview.md`](spec/v1.0/overview.md) for the complete structure.

| Chapter | File | Status | Notes |
| ------- | ---- | ------ | ----- |
| 1. Surface Language | `spec/v1.0/language.md` | ✅ Stable | Syntax and tensor-centric constructs. |
| 2. Core IR | `spec/v1.0/ir.md` | ✅ Stable | SSA-style tensor instruction set. |
| 3. Static Autodiff | `spec/v1.0/autodiff.md` | ✅ Stable | Reverse-mode differentiation rules. |
| 4. Shapes & Tensor Semantics | `spec/v1.0/shapes.md` | ✅ Stable | Broadcasting, reduction, indexing. |
| 5. Standard Library | `spec/v1.0/stdlib.md` | ✅ Stable | core, math, tensor, diff, io modules + RFC 0005 pure-MIND surface (std.vec/string/map/io on seven `__mind_*` intrinsics) + informative crypto/protocol primitive modules (KAT-verified primitives, plus the `std.https` client of v0.10.3; no revocation check). |
| 6. Error Catalog | `spec/v1.0/errors.md` | ✅ Stable | Error codes E1xxx–E6xxx. |
| 7. Conformance | `spec/v1.0/conformance.md` | ✅ Stable | Test corpus and compliance procedures. |
| 8. Versioning & Stability | `spec/v1.0/versioning.md` | ✅ Stable | Semantic versioning policy. |
| 9. MLIR Lowering | `spec/v1.0/mlir-lowering.md` | ✅ Stable | Feature-gated MLIR backend. |
| 10. Runtime Interface | `spec/v1.0/runtime.md` | ✅ Stable | CPU and GPU profile contracts. |
| 11. Security & Safety | `spec/v1.0/security.md` | ✅ Stable | Memory safety, determinism, supply chain. |
| 12. Performance & Benchmarks | `spec/v1.0/performance.md` | ✅ Stable | Targets and methodology (informative). |
| 13. Foreign Function Interface | `spec/v1.0/ffi.md` | ✅ Stable | C/C++/Python/Rust bindings. |
| 14. Future Extensions | `spec/v1.0/future-extensions.md` | ✅ Stable | BCI/neuro, systems programming, embedded SI, safety-critical systems roadmap (informative). |
| 15. Package Management | `spec/v1.0/package.md` | ✅ Stable | PubGrub resolver, lockfile format, SBOM, SLSA provenance, registry protocol. |
| 16. IR Stability | `spec/v1.0/ir-stability.md` | ✅ Stable | `mic@1` textual form as the runtime contract. Ratified by mindc 0.2.5 (Pratt + stable IR API); pure-MIND `__mind_*` intrinsic ABI ratified by mindc 0.4.2 (RFC 0005). `MIND_STDLIB_PATH` env-var override added by mindc 0.4.3 (Phase D₁); Named-struct parameter names preserved in error diagnostics by mindc 0.4.4 (Phase D₂a). Phase 6.2b grammar growth ratified by mindc 0.5.0: `while` statement form, `[T; N]` fixed-size array types + `[expr, …]` array literals, and unsigned-i64 literal reinterpret-cast. mindc 0.5.1 adds: `Instr::If` IR primitive with `scf.if`-style branch lowering, bitwise BinOps (`BitAnd`/`BitOr`/`BitXor`/`Shl`/`Shr` → `arith.andi`/`ori`/`xori`/`shli`/`shrsi`), branch-binding scope threading, and cdylib `--emit-shared` static-links the std-surface modules + a tiny runtime-support archive so the resulting `.so` is self-contained at `dlopen` time. All gated under `std-surface`; default-build hot path byte-identical (the `std-surface` gate was on by default as of mindc 0.7.1, so this opt-in byte-identity invariant now attaches to the `--no-default-features` low-level subset; cross-substrate Q16.16 byte-identity is preserved across the flip). **mindc 0.7.x** extends the surface with three new IR-canon layers, all anchored on the same `mic@1` `IRModule` shape: (a) `mic@2.1` MAP-extension carrier in compact IR (RFC 0014, the silent prereq for evidence chains), (b) compile-time evidence-chain emission (RFC 0016 Phase A inert + Phase B verifier), and (c) `mic@3` binary `IRModule` codec + evidence MAP epilogue + `mindc --emit-mic3` / `--emit-evidence` CLI flags (RFC 0021 steps 1–3). The `trace_hash` carried by the chain is **`SHA-256(canonical mic@3 bytes)`** — the full-fidelity binary `IRModule` (RFC 0016 GAP-1, `db5cb76`; re-anchored 2026-05-31 after a collision audit found `mic@1` text can drop function-body semantics, supersedes the original `mic@1`-text rule), making `mic@3` the load-bearing anchor for the whole attestation surface — `mic@1`-text and `mic@2.x`-anchored hashing is non-conformant. RFC 0021 step 4 (`mindc verify`) is shipped; steps 5–6 (`mic@2.x` → `mind-model@2` demotion, remaining oracle wiring) remain in progress. |
| 17. Architecture Registry | `spec/v1.0/registry.md` + `registry.toml` | 📋 Proposed | Normative owner, document and version for every public interface of the MIND ecosystem; consumers and their gates. Versioned with this specification. |
| 18. Core v1 Forms | `spec/v1.0/core-v1-forms.md` | 📋 Informative | Forms of the surface grammar with their status in Core v1: core, not in Core v1, extension or open. The grammar marks forms that are written for a later edition with "NOT IN CORE v1". |
| 19. Memory Model | `spec/v1.0/memory.md` | 📋 Proposed | Container records and their storage, raw memory and the mark `#[raw_memory]`, address validity, region blocks, and the defined stop of a failed check. |

## Documentation Areas

| Area | Scope | Status | Notes |
| ---- | ----- | ------ | ----- |
| Core language spec | `docs/spec/` | ✅ Stable | Content mirrors the latest compiler implementation. Minor clarifications welcome. |
| Standard library | `docs/spec/stdlib.md` | ✅ Stable | Aligned with the Core v1 specification. As of v0.7.1 the `std-surface` high-level layer is the shipped default (see the Compile-speed guarantee note in `spec/v1.0/stdlib.md`). |
| RFCs | `docs/rfcs/` | ✅ Stable | RFCs 0001–0021 authored in `star-ga/mind`; implemented set covers Core v1, MIC/MAP, toolchain, evidence chains. New proposals accepted via pull requests. |
| Language RFCs of this repository | `design/rfcs/` | 📋 Active | RFC 0001 (compact IR), RFC 0002 (Mind Agent Protocol), RFC 0022 to RFC 0027 (float determinism, type parameters, `impl` forms, patterns, module items, function generics) and the decision notes DN-1 to DN-89. |
| Design notes | `docs/design/` | ✅ Stable | Architecture diagrams and autodiff design complete. |
| Examples | `examples/` | ✅ Stable | Eleven MIND programs and four Core IR files. Four programs build and run with v0.10.9; the [guide](examples/README.md) gives the measured state of each file. |
| Conformance tests | `tests/` | ✅ Stable | 650 cases in the YAML format of [`conformance.md`](spec/v1.0/conformance.md), in seven categories. |
| Changelog | `docs/changelog.md` | ✅ Up to date | Released alongside each tagged compiler/runtime version. |

## Reference Implementations

| Implementation | Repo | Status | Notes |
| -------------- | ---- | ------ | ----- |
| MIND Compiler | [`star-ga/mind`](https://github.com/star-ga/mind) | 🟢 Reference compiler v0.10.9 | **v0.10.9 (2026-12-31) — faster native programs, more of the language on the native back end.** Read this before you move: some programs give another value (`fn main() { 5 }` ends with the status 0, and a `print` evaluates all its arguments before it writes), and forms that 0.10.8 built and that gave a wrong value are refused, with a message. Forms that release 0.11 refuses build with a warning that names the form to write. `mindc build --release` writes faster native programs. The native back end takes the values of a struct, `Option` and `Result`, a `match` on an integer, lists and `assert`. New modules for text (`std.string_edit`, `std.string_text`, `std.string_utf8`, `std.string_f64`, `std.string_f64_parse`) and for the key exchange on P-256 (`std.p256_ecdh`); `abs`, `min`, `max`, `clamp`, `pow` and `gcd` need no import. A static musl file for x86-64 Linux and one macOS file for both processors. Where the reference does not yet follow a rule of this specification, the rule says so. Full list in the [`star-ga/mind CHANGELOG`](https://github.com/star-ga/mind/blob/v0.10.9/CHANGELOG.md#0109---2026-12-31). **v0.10.8 (2026-12-25) — one width for small integers.** The result of a calculation on integers of 8, 16 or 32 bits has the width of the type of its operands in every place, so some programs give another value (`200 + 100` of two `u8` fields is 44); `mindc check` names each such calculation that goes into 64 bits, with the warning `value_change`. Forms that 0.10.6 built and that gave a wrong value, a crash or an address for some input are refused, with a message. Every float sum adds in one order, on every target, which changes the last bits of some results. New modules `std.bignum`, `std.bignum_text` and `std.rational` (MLIR back end). Full list in the [`star-ga/mind CHANGELOG`](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md). **v0.10.6 (2026-12-17) — string constants, path dependencies, compiler identity.** A `String` literal is one read-only constant on both back ends and makes no allocator call; in `mic@3` it is the opcode `const.str` (0x2D), and a module that holds one has wire version `0x05`. A path dependency in `Mind.toml` adds its modules to the build. `mindc` writes `evidence_chain.schema` 2 with the commit of the compiler in `evidence_chain.toolchain`, and `mindc verify` still accepts schema 1. On the MLIR back end a struct literal, a tuple and an enum constructor end the program with exit status 70 when the allocator fails. `mindc --version` prints the commit, the build configuration and the digest of the binary. The native lane mark stays `nblane02`. v0.10.5 has no release of its own: its changes are part of v0.10.6. Full list in the [`star-ga/mind CHANGELOG`](https://github.com/star-ga/mind/blob/v0.10.6/CHANGELOG.md#0106---2026-12-12). **v0.10.4 (2026-11-23) — native lane.** The native lane mark is `nblane02` (a compiler without it is refused with `native.compiler_mark`). The native compiler alone judges an `extern "C"` signature and names the refusal with keys 64 to 67; the host no longer refuses a free in a loop; the handle of a string literal is written at compile time into the read-only literal segment; ten more libc rows of the extern table (89 to 98); the native AVX2 group kernels are complete (`__mind_group_bank_i64` kind 87, `__mind_group_acc32_i64` kind 88 and the new `__mind_group_accrows_i64` kind 89), and kinds 87 and 88 now stop the program with a trap (SIGILL) on a reserved argument bit, where v0.10.3 did not; seven bounded exact-integer example programs in `examples/formal_verification/` of the compiler repository; `mindc verify --json` prints `scope` (RFC 0017 section 4.7); the release archive holds `std/`, `stdlib_manifest.txt` and `SHA256SUMS` beside the binary; `std.x25519` releases its work buffers. Full list in the [`star-ga/mind CHANGELOG`](https://github.com/star-ga/mind/blob/v0.10.4/CHANGELOG.md#0104---2026-11-23). **v0.10.3 (2026-11-18) — native backend by default.** `mindc build` uses the native backend when no `--backend` flag and no `[build] backend` key is given; `std.https` (TLS 1.3 client, no revocation check); opt-in ML-DSA-87 + SLH-DSA-SHAKE-256s hybrid evidence signing, with classical evidence signing retired; `extern "C"` ABI resolution and refusals; the canonical mic@3 aggregate carrier and the `0x04` draft codec. Full list in the [`star-ga/mind CHANGELOG`](https://github.com/star-ga/mind/blob/v0.10.3/CHANGELOG.md). **v0.10.2 — correctness-hardening batch (`corr2`).** A differential + net-verified sweep of silent-miscompile and fail-open classes: the signedness/width-erasure family (`u8`/`u16` intermediate-op wrap, `u64` signed `compare`/`div`/`rem`/`shr`, `x as bool`), bounds/arity checks, bare enum-payload patterns now resolved against the scrutinee enum (`corr2/#287-F3`), a `continue`-in-match-arm forward-phi fix, and the `Mind.toml` version-parity keystone gate. Cardinal invariant held throughout: **0 wrong-bytes** on every gate. Per-item detail in the [`star-ga/mind CHANGELOG`](https://github.com/star-ga/mind/blob/main/CHANGELOG.md). **v0.10.0 — Native-ELF self-host fixed point closed (2026-06-25, fully closed 2026-07-01): pure-MIND front-end byte-identical on all three gates (mic@1 text, mic@3 binary flip 7/7, native-ELF full seeded module 1 055 777 B). Native-ELF backend is the normative self-host target; MLIR-text is downstream-interchange. `ir_trace_hash` PT_NOTE is now self-computed (zero Rust-oracle bytes fed); Rust src/native has been deleted (fixtures frozen). Also: `f64` enum-payload fields and multi-field enum-payload variants construct, match, and run end-to-end (records stay uniformly i64-slotted; `f64` round-trips bit-exactly via `arith.bitcast`). v0.9.0 — narrow-int (`i32`/`u32`/`bool`) lowering in EVERY context (control flow, mixed-width arithmetic, narrow returns/branches) with cross-substrate shift-count determinism and ~10% faster compile. Keystone 7/7 + cross-substrate byte-identity preserved across both. v0.8.1 — pure-MIND self-host front-end byte-exact on the full 66/66 gap corpus (0 wrong-bytes, 0 fail-closed); the `mic@3` binary-IR self-host fixed-point is byte-identical; RFC 0012 tensor-native surface syntax shipped; release gate `#306` cleared.** **v0.7.1 — high-level execution surface EXECUTES on the shipped compiler; `std-surface` promoted to the shipped default (`default = ["std-surface"]`).** Ten desugaring "bricks" lower the high-level surface onto the existing low-level pipeline, each keystone-verified 7/7 across substrates: integer/literal match, enum-discriminant match, `Option`/payload match, string literals, struct field-write, nested-struct + borrow field access, method-as-field accessors (`s.len()`), and method-with-args UFCS (`v.push(x)` → `vec_push(v, x)`; an unresolved method fails loud rather than miscompiling). With the feature on by default, the high-level surface runs on every shipped binary while cross-substrate Q16.16 byte-identity is preserved (keystone 7/7 across the flip). Unpromoted constructs (by-value tuple/aggregate returns, `region { }`) are re-gated behind `std-surface-experimental` and **fail loud by default**. Generics have no syntax yet (parser-rejected). `--no-default-features` restores the low-level-only subset, byte-identical to the pre-flip default build. **v0.7.0 — credibility-ladder rung 3 graduation. Mindcraft RFC 0007 fully shipped (all 6 phases + MINDCRAFT-001 keystone); RFC 0008 all 7/7 phases shipped (KEYSTONE: cargo retired from pure-MIND compile loop); RFC 0010 Phases A/B/C shipped + E/F scaffolded; 13 stdlib modules; mindc doc; standalone binary releases.** Six-step Phase 2A sequence landed: trivia layer (`4cfe7b9`), formatter walker (`bfeffbe`), stability tests (`434da71`), CLI subcommand (`696027a`), criterion bench (`d1f10f6`), normative docs (current). `mindc fmt [PATHS...] [--check] [--diff] [--stdin]` rewrites `.mind` files to canonical form deterministically; `--check` is the CI gate. Config: `[mindcraft.format]` in `Mind.toml` (indent_width/max_line_length/trailing_comma). All Phase 2A formatter rules operational: indentation, top-level spacing, trailing comma, whitespace normalisation, string passthrough, blank-line collapse, comment attachment, idempotence. Normative reference at `docs/mindcraft/fmt.md`; RFC 0007 status updated. Phase 2B (soft line-wrap) deferred. Full test suite passes, bench-gate held: `vec.mind` ~45us, `mindc_mind/main.mind` ~1.8ms, synthetic 1000-LOC ~446us on commodity x86 CPU. **v0.6.7 — RFC 0006 mind-blas alignment hardening (`mind@e921ed6`, tag `v0.6.7`).** Every std-surface `llvm.load → vector<…>` (dot_f32_v/dot_q16_v/dot_l1_q16_v/f32 L1·L∞/`VecLoad`·`VecLoadI32`) now emits explicit `{alignment = 4 : i64}` → `vmovups`, matching the inc-3b matmul fix; pre-empts the `vmovaps` GP-fault when the #230 encode rewire passes interior catalog-row pointers to `dot_q16_v`. Contract-neutral (changes the move, never the bytes): #57 byte-identity re-verified **exact** for dot_q16_v+dot_l1_q16_v, dot_f32_v 1e-4 intact; default release byte-identical + bootstrap fixed-point byte-identical (next_id 206) → bench-gate 0.0%. **v0.6.6 — RFC 0006 mind-blas Track B increment 3b (`mind@2dd896d`, tag `v0.6.6`).** Native vectorised row-major `matmul_rmajor_f32_v`: outer `scf.for` over rows + inlined inc-1 `dot_f32` 8-lane reduction + scalar tail, returns 0 like the Track A oracle; same 1e-4 f64 contract as `dot_f32_v`; verified `(1,1)`…`(128,384)` incl the `(2,17)` regression case. Root-caused+fixed a `vector<8xf32>` `llvm.load` natural-32B-alignment GP-fault (→ `{alignment = 4}` / `vmovups`); confirmed **not** a nested-`scf.for` lowering defect (valid MLIR, independently audited). default release binary byte-identical + bootstrap fixed-point byte-identical (next_id 206) → bench-gate 0.0%; `blas_vec_q16_smoke` 6/6. Direct latency lever for the mind-nerve native-encode GEMMs. **v0.6.5 — RFC 0006 mind-blas Track B increment 3a (`mind@38611f2`, tag `v0.6.5`, CI success).** Native Q16.16 **L1** vector path `dot_l1_q16_v` (`vector<8xi64>` widen → signed-subtract → arith-only `maxsi(d,0-d)` abs → i64-lane accumulate → associative `vector.reduction <add>` → scalar tail), byte-identical to the Track A scalar oracle `__mind_blas_dot_l1_q16` at all RFC lengths — **cross-arch bit-identity gate #57 now CLOSED for BOTH the thesis-pure vector dot and vector L1** (single-x86-host scope). No new IR variants (additive-only, like `dot_q16_v`); all `std-surface`-gated; default release binary byte-identical base↔inc-3a (reproducible) and bootstrap IR byte-identical (next_id 206) → bench-gate 0.0%; `blas_vec_q16_smoke` 5/5. **v0.6.4 — RFC 0006 mind-blas Track B increment 2 (`mind@8e4b925`, tag `v0.6.4`, CI 6/6 green).** Q16.16 vector path `dot_q16_v` byte-identical to the Track A scalar oracle at all lengths — **cross-arch bit-identity gate #57 CLOSED for the thesis-pure vector dot** (single-x86-host scope). Adds `Instr::VecStore`, `VecLoadI32`, `VecMulAddQ16`, `VecReduceAddI64`, and f32 `dot_l1_f32_v`/`dot_linf_f32_v`. v0.6.3 first landed Track B inc 1 (native vector-dialect `dot_f32`). Bootstrap fixed-point byte-identical (10,889 / 206 SSA, bootstrap uses no vector ops); bench-gate 0.0% (default binary byte-identical c130db3↔8e4b925); 519 std-surface tests; Track A `blas_smoke` 12/12 + inc-1 `blas_vec_smoke` 3/3 intact. Increment 3a (`dot_l1_q16_v`) shipped v0.6.5 and 3b (vectorised `matmul_rmajor_f32_v`) shipped v0.6.6, both above. Deferred to a later increment (RFC §9.3c): `@target(...)` per-call substrate annotation, cross-module `use std.blas` inlining, defensive `{alignment=4}` on the other `dot_*_v` kernels. **v0.6.2 — negative-literal correctness fix (bug #11) on the Bootstrap fixed-point.** v0.6.2 (`mind@969c2da`, tag `v0.6.2`) adds the missing `Node::Neg` arm in IR lowering: bare negative integer/float literals and any unary-minus expression were silently lowered to `const 0` (the catch-all path) — surfaced by the pure-MIND lookup-table work whose generated `-65536`/`-524288` entries were being zeroed. 519 tests pass; bench-gate improved (small_matmul −1.2 %, medium_mlp −1.8 %, large_network −0.2 %); the v0.6.1 fixed-point oracle is unchanged (bootstrap sources contain zero negative literals). Cumulative compiler bugs surfaced + closed by the pure-MIND self-host / end-to-end discipline: **11** (10 from the ladder + fixed-point, +1 negative-literal). **v0.6.1 — Bootstrap fixed-point REACHED.** The pure-MIND mindc — `examples/mindc_mind/main.mind` (1,084 LOC of `.mind` source merging the lexer + parser + type-checker + MLIR-text emitter, with helpers deduplicated) — compiled via `mindc --emit-shared` to a 78,488-byte cdylib, then fed its own source as input: the returned 10,889 bytes of MLIR text (206 SSA values) is **byte-identical to mindc-Rust's `--emit-ir` output on the same source**. v0.6.0 first proved self-host on a small fixture (148-byte MLIR byte-identical); v0.6.1 closes the loop. The Rust implementation is now decorative — only required for the initial bootstrap. Fixed-point closure surfaced + fixed two narrow emitter gaps (`UseDecl` stub emission + `StructDef` parsing + stub emission) at `e29b734`. Cumulative compiler bugs surfaced + closed by the self-host ladder + fixed-point: 0 (lexer) + 3 (parser) + 3 (typecheck) + 1 (emit_ir) + 0 (apex) + 3 (fixed-point: 1 UseDecl, 1 StructDef parse, 1 StructDef emit) = **10**. Frontend floor 2.80–17.10 µs (post-RFC-0005 baseline, +7% gate, preserved through every addition). |
| MIND Runtime | `mind-runtime` | 🟢 CPU backend shipped (open-core) | v0.2.x, 17-symbol C ABI under `--features ffi,eval,serving`, audit-hardened, cargo-deny supply chain audit. CPU backend is shipped; GPU + accelerator backends are available under the commercial license (open-core). **Cross-substrate bit-identical determinism of every operation across CPU, GPU and accelerators is the roadmap, not a shipped guarantee. GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026).** |

### Notes moved from the Runtime, the Security and the FFI chapters

These notes describe the reference runtime and an audit of earlier versions of the reference
implementations. They were part of the Runtime chapter and of the Security chapter, which are normative;
they are not rules of the specification, and they were not measured with the release binary of the
compiler, which has no runtime library of its own and no C header output.

#### Reference runtime (`mind-runtime`)

##### CPU backend (shipped, open-core)

The reference runtime (`mind-runtime`) v0.2.x provides a stable CPU backend:

- **Status**: Shipped with open-core license
- **Features**: Core tensor operations, error handling, memory management
- **Platforms**: Linux, macOS, Windows (x86-64, ARM64)
- **API**: C FFI under `--features ffi` with 17-symbol ABI and audit-hardened code

##### GPU backends (open-core, not production-shipped)

Advanced GPU backends are available under the commercial license:

| Backend | Status | Platforms |
|---------|--------|-----------|
| **CUDA** | Open-core | NVIDIA GPUs with CUDA 12+ |
| **Metal** | Open-core | macOS 10.15+ / iOS 13+ |
| **ROCm/HIP** | Open-core | AMD GPUs with ROCm 5.0+ |
| **WebGPU** | Open-core | Cross-platform (browsers, native) |

> **Note**: GPU backends are distributed under commercial terms. CPU backend is sufficient for
> many use cases. **Cross-substrate bit-identical determinism of every operation across CPU, GPU and accelerators is a
> roadmap goal, not a shipped guarantee. GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026).**

##### Tensor constraints

Tensors in the reference runtime MUST satisfy these constraints:

| Constraint | Requirement |
|------------|-------------|
| Dtype | `i32`, `f32` (additional types planned for future releases) |
| Alignment | 4-byte alignment required (element count must be multiple of 4 for GPU) |

Tensors that violate these constraints are rejected at allocation time.

##### Core operations

The reference runtime supports:
- **Reductions**: `sum`, `mean` (scalar output)
- **Elementwise**: `add`, `mul`, `relu`
- **Linear algebra**: `matmul`, `dot` (CPU; GPU available under commercial license)
- **Shape ops**: `reshape`, `transpose`

Additional operations planned for future releases.
- **WebGPU**: Chrome 113+, Firefox 120+, Safari 17+ (production)
- **LLVM version**: 18 (for JIT adapter)
- **Rust version**: 1.73+ (minimum)

##### Integer overflow handling

The runtime uses different strategies based on context:

- **Checked arithmetic**: Used for user-controlled inputs (shapes, axes); returns `ExecError::InvalidArg` on overflow
- **Saturating arithmetic**: Used for stride calculations; saturates to `usize::MAX`
- **Wrapping arithmetic**: Used for safe reverse-indexing in `broadcast_shape()`

#### Audit hardening (v0.2.1)

As of v0.2.1, the reference implementations have undergone a deep research audit with the following findings addressed:

##### Compiler hardening (C1-C7)

| Finding | Description | Remediation |
|---------|-------------|-------------|
| C1 | Conv2d IR verifier accepted zero strides and negative axes | Verifier rejects stride ≤ 0 and axis < 0 |
| C2 | String interning had no DoS protection | Rate limit: MAX_INTERNED_STRINGS = 100,000 |
| C3 | IR printer non-deterministic function iteration | Sorted iteration for deterministic output |
| C4 | Constant folding lacked bounds checking | Rejects division-by-zero and integer overflow |
| C5 | Type checker missing array bounds validation | Bounds checked at compile time |
| C6 | FnDef body verifier did not enforce SSA scope | Use-before-def detection in body blocks |
| C7 | Eval NaN/Inf propagation undefined | Explicit NaN/Inf handling with propagation rules |

##### Runtime hardening (R2-R6, S1-S6)

| Finding | Description | Remediation |
|---------|-------------|-------------|
| R2 | Deallocate did not clear handle data | Handle data zeroed on deallocation |
| R3 | Conv2d accepted stride=0 at runtime | Runtime validation rejects stride ≤ 0 |
| R4 | Conv2d lacked padding correctness tests | Padding verified with expected output dimensions |
| R5 | Conv2d kernel > input produced undefined results | Explicit validation and error return |
| R6 | Conv2d determinism not verified | Bit-identical results confirmed across 5 runs |
| S1-S6 | Supply chain audit configuration | cargo-deny with license, advisory, and ban checks |

##### Supply chain audit (A1)

Both repositories now enforce `cargo-deny` in CI, covering:
- **Advisories**: RustSec advisory database with 30-day SLA for high-severity CVEs
- **Licenses**: Explicit allowlist (MIT, Apache-2.0, BSD-3-Clause, MPL-2.0, Unicode-3.0, CDLA-Permissive-2.0)
- **Bans**: Duplicate crate detection (warn level)
- **Sources**: Registry verification

##### Performance impact

Audit hardening introduced negligible performance regression:
- v0.2.0: 347,000 compilations/sec
- v0.2.1: 338,000 compilations/sec (-2.6%)
- 100% bit-level determinism preserved (4/4 tests, SHA256 verified)

#### C interface of a generated header (moved from the FFI chapter)

These notes describe the C interface that the reference compiler generates when it is built with its
optional C interface feature. They were part of the FFI chapter, which is normative; they are not rules of
the specification, and the release binary of the compiler cannot show them. The text is the text of that
chapter as it was written for v0.10.0.

##### Tensor descriptors

The reference compiler (v0.10.0) emits the following C API (feature: `ffi-c`):

```c
// Data type enumeration (reference compiler v0.10.0)
typedef enum {
    MIND_I32 = 0,
    MIND_F32 = 1,
} MindDType;

// Shape descriptor
typedef struct {
    uint32_t rank;              // Number of dimensions
    const uint64_t* dims;       // Array of dimension sizes [d0, d1, ..., dN]
} MindShape;

// Tensor descriptor for FFI boundary
typedef struct {
    MindDType dtype;            // Data type enum
    MindShape shape;            // Shape descriptor
    void* data;                 // Pointer to contiguous data buffer
    uint64_t byte_len;          // Total byte length of data buffer
} MindTensor;

// I/O descriptor (pairs a name with a tensor)
typedef struct {
    const char* name;           // Name of input or output
    MindTensor tensor;          // The tensor data
} MindIO;

// Model metadata
typedef struct {
    uint32_t inputs_len;        // Number of inputs
    uint32_t outputs_len;       // Number of outputs
    const char* model_name;     // Name of the model
    uint64_t model_version;     // Model version
} MindModelMeta;
```

##### Function signatures

The reference compiler (v0.10.0) generates the following core FFI functions:

```c
// Get model metadata
int mind_model_meta(MindModelMeta* out);

// Get model input/output descriptors
int mind_model_io(
    MindIO* inputs_out, uint32_t cap_inputs,
    MindIO* outputs_out, uint32_t cap_outputs
);

// Run inference
int mind_infer(
    const MindIO* inputs, uint32_t inputs_len,
    MindIO* outputs, uint32_t outputs_len
);

// Memory management
void* mind_alloc(uint64_t size);
void mind_free(void* p);

// Error handling
const char* mind_last_error(void);
```

**Return values**: Functions return 0 on success, negative values on error. Error details are available via `mind_last_error()`.

##### Reference implementation C API

The MIND compiler (feature flag: `--features ffi-c`) generates a stable C FFI interface. The reference runtime provides an open-core C API for model execution and memory management.

##### Core API (open-core)

The minimum stable API (as of v0.10.0) consists of:
- 6 exported functions (lifecycle + memory + inference + errors)
- 2 enumeration types (data types, model metadata)
- 4 struct types (shape, tensor, I/O descriptor, model metadata)

##### Memory semantics

- **Tensor storage**: Heap-allocated via `mind_alloc()`
- **Allocation**: Caller-managed; zero-initialization is not guaranteed
- **Deallocation**: Caller must call `mind_free()` on all allocations
- **Memory layout**: Row-major (C-style contiguous)
- **Data pointer lifetime**: Caller retains ownership; buffers must remain valid for the duration of API calls

## Toolchain Features (mindc v0.10.9)

| Feature | RFC | Status | Version | Canonical Spec |
| ------- | --- | ------ | ------- | -------------- |
| Self-hosted compiler (bootstrap fixed-point) | — | ✅ Complete | v0.6.1 | `examples/mindc_mind/` in `star-ga/mind` |
| `mic@3` binary-IR self-host fixed-point (byte-identical) + front-end byte-exact on the full **66/66** gap corpus (0 wrong-bytes, 0 fail-closed); CI-gated by `mic3_flip_smoke.py` + `gap_corpus_smoke.py` | — | ✅ Complete | v0.8.0–v0.8.1 | `examples/mindc_mind/` + `tests/selfhost_gaps/` in `star-ga/mind` |
| mind-blas dense-vector surface (Track A + B) | RFC 0006 | ✅ Complete | v0.6.3–v0.6.7 | [`docs/rfcs/0006-mind-blas.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0006-mind-blas.md) |
| Mindcraft: `mindc fmt` | RFC 0007 Phase 2A | ✅ Shipped | v0.6.8 (`6e36fa3`) | [`docs/rfcs/0007-mindcraft.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0007-mindcraft.md) |
| Mindcraft: lint rule infrastructure | RFC 0007 Phase 3 | ✅ Shipped | v0.6.8 (`ccbaba9`) | [`docs/rfcs/0007-mindcraft.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0007-mindcraft.md) |
| Mindcraft: 5 named lint rules | RFC 0007 Phase 4 | ✅ Shipped | v0.6.8 (`5ff5367`) | [`docs/rfcs/0007-mindcraft.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0007-mindcraft.md) |
| Mindcraft: `mindc check` project driver | RFC 0007 Phase 5 | ✅ Shipped | v0.6.8 (`1442a31`) | [`docs/rfcs/0007-mindcraft.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0007-mindcraft.md) |
| Mindcraft: `--fix`, CI workflow, LSP reporter | RFC 0007 Phase 6 | ✅ Shipped | v0.6.8 (`15f9960`) | [`docs/rfcs/0007-mindcraft.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0007-mindcraft.md) |
| MINDCRAFT-001: `pub` keyword AST + formatter | RFC 0007 keystone | ✅ Shipped | v0.6.8 (`1d988bd`) | [`docs/rfcs/0007-mindcraft.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0007-mindcraft.md) |
| RFC 0008 spec (`mindc build` / `mindc test`) | RFC 0008 | ✅ Spec complete | v0.6.8 (`20c3c1c`) | [`docs/rfcs/0008-mindc-build.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0008-mindc-build.md) |
| `mindc build` single-crate orchestrator | RFC 0008 Phase A | ✅ Shipped | v0.6.8 (`d5bb605`) | [`docs/rfcs/0008-mindc-build.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0008-mindc-build.md) |
| `mindc test` discovery + parallel runner | RFC 0008 Phase B | ✅ Shipped | v0.6.8 (`9c8fb6f`) | [`docs/rfcs/0008-mindc-build.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0008-mindc-build.md) |
| Workspace support (`[workspace] members`) | RFC 0008 Phase C | ✅ Shipped | v0.6.8 (`267a9a6`) | [`docs/rfcs/0008-mindc-build.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0008-mindc-build.md) |
| External path deps + content-hash drift | RFC 0008 Phase D | ✅ Shipped | v0.6.8 (`7117b2a`) | [`docs/rfcs/0008-mindc-build.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0008-mindc-build.md) |
| Git deps + `Mind.lock` mandatory enforcement | RFC 0008 Phase E | ✅ Shipped | v0.6.8 (`f27789f`) | [`docs/rfcs/0008-mindc-build.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0008-mindc-build.md) |
| Incremental compilation cache | RFC 0008 Phase F | ✅ Shipped | v0.7.0 (`01fc039`) | [`docs/rfcs/0008-mindc-build.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0008-mindc-build.md) |
| Bootstrap `mind` with `mindc build` (KEYSTONE) | RFC 0008 Phase G | ✅ Shipped | v0.7.0 (`faa6027`) | [`docs/rfcs/0008-mindc-build.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0008-mindc-build.md) |
| extern "C" + SysV/Win64 ABI | RFC 0010 Phase A/B/C | ✅ Shipped | v0.7.0 | [`docs/rfcs/0010-memory-safety-and-c-abi.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0010-memory-safety-and-c-abi.md) |
| Three-tier memory model: `region { }` + `GenRef` (as of v0.7.1 the `region { }` interior is re-gated behind `std-surface-experimental` and fails loud under the default feature set; `GenRef` remains in the shipped surface) | RFC 0010 Phase J-A/J-B | ✅ Shipped | v0.7.0 (`region { }` experimental v0.7.1) | [`docs/rfcs/0010-memory-safety-and-c-abi.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0010-memory-safety-and-c-abi.md) |
| std.mlir + std.llvm C API scaffolds | RFC 0010 Phase E/F | ✅ Scaffolded | v0.7.0 | [`docs/rfcs/0010-memory-safety-and-c-abi.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0010-memory-safety-and-c-abi.md) |
| 13 stdlib modules (vec/string/map/io/blas/toml/json/regex/net/fs/process/mlir/llvm) | RFC 0005 + RFC 0006 + v0.7.0 | ✅ Complete | v0.7.0 | `std/` in `star-ga/mind` |
| High-level execution surface — 10 desugaring "bricks" (literal/enum/`Option`/string/struct-write/nested-borrow/method-as-field/method-args-UFCS), each keystone 7/7 across substrates | RFC 0005 + RFC 0012 | ✅ Executes on shipped compiler | v0.7.1 | `std/` + desugar pipeline in `star-ga/mind` |
| `std-surface` promoted to shipped default (`default = ["std-surface"]`); cross-substrate Q16.16 byte-identity preserved (keystone 7/7); `--no-default-features` restores low-level-only subset | RFC 0005 | ✅ Shipped (default) | v0.7.1 | `Cargo.toml` + `std/` in `star-ga/mind` |
| Unpromoted constructs (by-value tuple/aggregate returns, `region { }` interior) re-gated behind `std-surface-experimental`, **fail loud by default** | RFC 0005 + RFC 0010 | ✅ Shipped (fail-loud) | v0.7.1 | `Cargo.toml` + frontend in `star-ga/mind` |
| `mindc doc` HTML documentation generator | — | ✅ Phase 1 shipped | v0.7.0 | `src/doc/` in `star-ga/mind` |
| Standalone binary release (linux x64/arm64, macos x64/arm64, windows x64) | — | ✅ Complete | v0.7.0 (archive layout: v0.10.4) | `.github/workflows/release.yml` + `scripts/install.sh`. Since v0.10.4 each archive also holds `std/`, `stdlib_manifest.txt` and `SHA256SUMS` beside the binary; the installers unpack the archive and install only the binary. |
| RFC 0009 federation-first package layer (spec) | RFC 0009 | ✅ Spec complete | v0.7.0 | [`docs/rfcs/0009-federation-package-layer.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0009-federation-package-layer.md) |
| RFC 0011 async + structured concurrency (spec) | RFC 0011 | ✅ Spec complete | v0.7.0 | [`docs/rfcs/0011-async-and-structured-concurrency.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0011-async-and-structured-concurrency.md) |
| RFC 0010 G1: drop vestigial melior/inkwell deps | RFC 0010 Phase G1 | ✅ Shipped | v0.7.0 | [`docs/mindcraft/rfc0010-phase-ghi-migration-plan.md`](https://github.com/star-ga/mind/blob/main/docs/mindcraft/rfc0010-phase-ghi-migration-plan.md) |
| `mic@2.1` MAP-extension carrier (compact IR) | RFC 0014 | ✅ Shipped | v0.7.x (post-tag) | `spec/mic/mic2.1-spec.md` + `mind/src/ir/compact/v2/` |
| Compile-time evidence-chain emission (Phase A inert + Phase B verifier) | RFC 0016 | ✅ Shipped | v0.7.x (post-tag, mind@`e7c8c28`/`cadca87`) | [`docs/rfcs/0016-…`](https://github.com/star-ga/mind/blob/main/docs/rfcs/) |
| Evidence `trace_hash` anchored on canonical `mic@3` bytes | RFC 0016 GAP-1 (re-anchored 2026-05-31) | ✅ Shipped | v0.7.x (post-tag, mind@`db5cb76`) | `mind/src/ir/evidence.rs` |
| `mic@3` binary `IRModule` codec (additive) | RFC 0021 step 1 | ✅ Shipped | v0.7.x (post-tag) | `mind/src/ir/compact/v3/` |
| Evidence MAP epilogue on `mic@3` | RFC 0021 step 2 | ✅ Shipped | v0.7.x (post-tag) | `mind/src/ir/compact/v3/evidence.rs` |
| Canonical aggregate semantic carrier for `mic@3` | — | ✅ Reference compiler v0.10.3; frozen wire extension pending | v0.10.3 | [Reference commit 338ce416](https://github.com/star-ga/mind/commit/338ce416e3240d1c1e3f4361ecf495f7b557feb5), merged through [PR #255](https://github.com/star-ga/mind/pull/255), carries aggregate schemas and function/SSA types in memory. Checked body/hash/evidence emission refuses unencodable metadata; strict decoding uses the consumed body/MAP boundary. Bare readers reject `0x03` before losing aggregate tables; wire layouts remain unchanged. This initial carrier did not define `0x04`; the following row records the later draft codec. Cross-profile semantic identity and native aggregate execution remain separate work. |
| `mic@3` `0x04` scalar-stage codec | — | 📝 Reference compiler v0.10.3; wire remains draft | v0.10.3 | [Implementation status](docs/spec/mic3-v04-status.md) and [compiler draft at `66f43a6b`](https://github.com/star-ga/mind/blob/66f43a6bed42709047682b28cef6bd8e27118c7b/docs/mic3-v04-draft.md). Checked scalar transport and complete body/MAP admission are implemented; no versioned `0x04` protocol release or native aggregate parity is claimed. |
| Pure-MIND `0x04` core-body mirror | — | 🚧 In compiler v0.10.3 (PR #264 commits); parity obligations open | v0.10.3 | [Compiler PR #264](https://github.com/star-ga/mind/pull/264) extends executable byte re-emission through the core body with selected scoped metadata checks. [Current limits and open parity obligations](docs/spec/mic3-v04-status.md#experimental-body-mirror-and-resource-limits) remain separate from production decoder adoption and native aggregate support. |
| `mindc --emit-mic3` / `--emit-evidence` CLI flags | RFC 0021 step 3 | ✅ Shipped | v0.7.x (post-tag) | `mind/src/bin/mindc.rs` |
| `mindc verify` CLI (hash + SSA + `--require-strict-fp` / `--require-deterministic` / `--signer-pubkey`) | RFC 0021 step 4 + RFC 0017 | ✅ Shipped | v0.10.x | [`docs/rfcs/0021-canonical-ir-unification.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0021-canonical-ir-unification.md) |
| `mic@2.x` → `mind-model@2` demotion + remaining oracle wiring | RFC 0021 steps 5–6 | 🚧 In progress | post-v0.10 | [`docs/rfcs/0021-canonical-ir-unification.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0021-canonical-ir-unification.md) |
| `__mind_load_i8` / `__mind_store_i8` byte-precise intrinsics (additive) | RFC 0005 Phase 1.6 (#306 path-B) | ✅ Shipped | v0.7.x (post-tag, mind@`0e7dd6c`) | `mind/runtime-support/mind_intrinsics.c` |
| `std.string` / `std.sha256` / `std.toml` site migration to byte-precise stores | #306 keystone re-bless | ✅ Closed | v0.7.x (post-tag, `mind@a664a71`; present at `45846292`) | [`std/` sources](https://github.com/star-ga/mind/tree/45846292638920a7865085fd0f3019c74d876bfb/std) + [migration commit](https://github.com/star-ga/mind/commit/a664a71e) |
| Cross-substrate bit-identity CI gate (AVX2 + NEON hash comparison, `MIND_BENCH_REQUIRE` hard-fail; CPU measured; GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026)) | RFC 0015 | ✅ Shipped | v0.7.x (post-tag, mind@`3037c04`) | [`docs/rfcs/0015-cross-substrate-bit-identity.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0015-cross-substrate-bit-identity.md) |
| `mindc verify` artifact verification surface (hash-equality; optional pinned-signer mode) | RFC 0017 | ✅ Shipped (unsigned default; signing opt-in) | v0.10.x | [`docs/rfcs/0017-mindc-verify.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0017-mindc-verify.md) |
| `mindc verify --json` prints `scope` (`whole_program` or `partial`) | RFC 0017 section 4.7 | ✅ Shipped | v0.10.4 | [`docs/rfcs/0017-mindc-verify.md` section 4.7](https://github.com/star-ga/mind/blob/v0.10.4/docs/rfcs/0017-mindc-verify.md#47-the-scope-key) |
| Bare-metal substrate lowering tier (no-OS, static-memory, RFC 0015 determinism obligations) | RFC 0018 | 📝 Draft (authored 2026-05-29) | targets post-v0.7.1 | [`docs/rfcs/0018-bare-metal-substrate.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0018-bare-metal-substrate.md) |
| Deterministic agent substrate (`agent.*` MAP namespace, RFC 0016 §3.3 trace-hash fold) | RFC 0019 | 📝 Draft (authored 2026-05-29, task #294) | targets post-v0.7.1 | [`docs/rfcs/0019-deterministic-agent-substrate.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0019-deterministic-agent-substrate.md) |
| mind-bench reproducibility harness (`wedge-score`, `agent-state-replay-*` workloads) | RFC 0020 | 📝 Draft | targets v0.7.1+ | [`docs/rfcs/0020-mind-bench-reproducibility-harness.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0020-mind-bench-reproducibility-harness.md) |
| Narrow-int (`i32`/`u32`/`bool`) lowering in every context — control flow, mixed-width arithmetic, narrow returns/branches; cross-substrate shift-count determinism | — | ✅ Shipped | v0.9.0 | `src/` in `star-ga/mind` |
| `f64` enum-payload fields + multi-field enum-payload variants construct/match/run (i64-slotted record, bit-exact `f64` round-trip) | — | ✅ Shipped | v0.10.0 | `tests/enum_match_run.rs` in `star-ga/mind` |
| Pure-MIND crypto & protocol primitive modules — AES-128-GCM, ChaCha20-Poly1305, SHA-256, SHA-512 / SHA-384, HKDF, Keccak/SHA-3, X25519, RSA-PSS + ECDSA-P256 verify, ML-KEM-768, X25519MLKEM768, X.509 parse+verify (with ECDSA P-384 verify) and server-chain path validation (`x509_verify_server_chain`, v0.10.3), TLS 1.3 key schedule/record/Finished/handshake-crypto (RFC 8448 replay), HPACK decode, HTTP/2 framing; `x509_verify_server_chain_ev` (v0.10.4); `std.x25519` releases its work buffers (v0.10.4). **HPACK decode-only.** `std.https` (v0.10.3: TLS 1.3 client and authenticated HTTPS GET/POST) is listed apart from the KAT-verified primitives: a call is a world read and is refused without `--allow-nondeterministic`; its server profile is an RSA-2048 leaf, with no revocation check (CRL, OCSP) | — | ✅ Shipped (primitives KAT-verified; `std.https` tested against loopback and OpenSSL servers; honest scope) | v0.10.x | `std/` in `star-ga/mind` + `spec/v1.0/stdlib.md` |
| **Native-ELF backend** (`src/native`) designated as **normative self-host target** (determinism-by-construction); MLIR-text backend demoted to downstream-interchange / exotic-chip-reach | — | ✅ Pivot ratified | v0.10.0 (2026-06-24) | `spec/v1.0/mlir-lowering.md` + `design/principles.md` in `star-ga/mind-spec` |
| **Native-ELF self-host fixed point closed** — pure-MIND front-end reproduces byte-for-byte: (a) mic@1 IR-text bootstrap fixed point, (b) mic@3 canonical-binary-IR flip (7/7), (c) native x86-64/ELF emit of the full seeded module (21 stdlib modules + `main.mind`, 1 055 777 B). The `ir_trace_hash` PT_NOTE is now self-computed (zero Rust-oracle bytes fed anywhere in the loop) and the now-redundant Rust `src/native` backend (2441 lines) has been deleted, its output frozen as test fixtures. Honest scope: the **bootstrap/front-end self-hosts**; full-chain Rust-independence of the whole toolchain remains roadmap — tracked below under the Rust-independence (RI) track. | — | ✅ Front-end fixed point closed | v0.10.0 (2026-07-01) | `examples/mindc_mind/` in `star-ga/mind` |
| **Rust-independence (RI) track.** The native-ELF backend is the pure-MIND emitter in `examples/mindc_mind` (no `src/native`). Closed: mic@3 canonicality (RI-A), native-ELF scalar-float + tensor/SIMD emit with zero MLIR/LLVM (RI-B1/B2), the pure-MIND host driver — `check` subcommand, argv/file-IO intrinsics (RI-C), and the native-ELF self-host **reproduction fixed point** (RI-E1: a frozen pure-MIND stage-0 ELF re-compiles the compiler byte-identically, zero Rust/LLVM in the chain). The bounded **RI-D driver path is landed**: `mindc build --backend native` resolves the manifest entry and captured local imports, enforces export scope and entry-owned `main`, and emits a runnable ELF for admitted scalar/control-flow modules through the pure-MIND emitter, with no MLIR-tool fallback. Imported aliases, structs, and enums refuse until lowering preserves each source owner. **Honest scope:** the host-side driver remains Rust code; aggregate/full-language native coverage, a general register allocator, and full-chain Rust independence remain roadmap. The default-backend flip shipped in v0.10.3: `mindc build` with no `--backend` flag and no `[build] backend` key uses the native backend. | — | 🚧 In progress | RI-A/B/C/E1 closed; bounded RI-D path landed | [`star-ga/mind` PR #257](https://github.com/star-ga/mind/pull/257) |
| Native backend is the default backend of `mindc build` | — | ✅ Shipped | v0.10.3 | `spec/v1.0/mlir-lowering.md` |
| Native lane mark `nblane02`; extern refusal keys 64 to 67 (`lane.extern.*`) named by the native compiler; `lane.alloc.free_in_loop` removed; string literal handle in the read-only segment; `lane.string.raw_newline` and `lane.string.escape`; the free-list runtime of the `default` memory profile | — | ✅ Shipped (informative) | v0.10.4 | [Native backend refusals](spec/v1.0/mlir-lowering.md#native-backend-refusals-informative) |
| Memory profiles `default` and `bounded` (flag `--native-profile`, values `default` and `bounded`) | — | ✅ Shipped (informative) | v0.10.3 | [Native backend refusals](spec/v1.0/mlir-lowering.md#native-backend-refusals-informative) |
| Group intrinsic rows `__mind_group_bank_i64` (87), `__mind_group_acc32_i64` (88), `__mind_group_accrows_i64` (89): complete AVX2 family; a reserved argument bit traps in kinds 87 and 88 (changed against v0.10.3) | — | ✅ Shipped (informative) | 87 and 88: v0.10.3, trap on reserved bits: v0.10.4; 89 and the full set of modes: v0.10.4 | [Native backend refusals](spec/v1.0/mlir-lowering.md#native-backend-refusals-informative) |
| Example programs `examples/formal_verification/`: seven bounded exact-integer programs and the runner `run_all.sh` (each program checks its own values over a fixed input range and exits 0 only when every check passes) | — | ✅ Shipped (informative) | v0.10.4 | [`examples/formal_verification/README.md`](https://github.com/star-ga/mind/blob/v0.10.4/examples/formal_verification/README.md) |
| `mindc --version` prints three lines: version with commit, build configuration, SHA-256 of the binary | — | ✅ Shipped | v0.10.5 | [Change log of v0.10.5](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0105---2026-12-08) |
| Git dependencies: a dependency with a symlink and a git ref that starts with `-` are refused | — | ✅ Shipped | v0.10.5 | [Change log of v0.10.5](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0105---2026-12-08) |
| Parser limits: 256 nesting levels and the expression height 200, refused with `E1108` in place of a stack overflow | — | ✅ Shipped | v0.10.5 | [Change log of v0.10.5](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0105---2026-12-08) |
| `mindc verify` reads the evidence keys strictly: each required key exactly once, every other value fails closed | — | ✅ Shipped | v0.10.5 | [Change log of v0.10.5](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0105---2026-12-08) |
| Native back end: `#[raw_memory]` and `#[raw_memory(sealed)]` on a function | — | ✅ Shipped | v0.10.5 | [Change log of v0.10.5](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0105---2026-12-08) |
| A String literal is one read-only constant; in `mic@3` it is the opcode `const.str` (0x2D), and a module that holds one has wire version 0x05 | — | ✅ Shipped | v0.10.6 | [Change log of v0.10.6](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0106---2026-12-12) |
| A failed allocation for a struct, a tuple or an enum value stops with exit status 70 | — | ✅ Shipped | v0.10.6 | [Change log of v0.10.6](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0106---2026-12-12) |
| A path dependency adds its modules to the build, and `Mind.lock` is checked before they are read | — | ✅ Shipped | v0.10.6 | [Change log of v0.10.6](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0106---2026-12-12) |
| `evidence_chain.schema` 2; `evidence_chain.toolchain` names the commit of the compiler | — | ✅ Shipped | v0.10.6 | [Change log of v0.10.6](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0106---2026-12-12) |
| One width for small integers: a calculation on 8, 16 or 32 bits has the width of its operands in every place; `mindc check` names each place where the value changes | — | ✅ Shipped | v0.10.8 | [Change log of v0.10.8](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0108---2026-12-25) |
| Every float sum adds in one order, on every target ([order of a sum](spec/v1.0/ir.md#order-of-a-sum)) | — | ✅ Shipped | v0.10.8 | [Change log of v0.10.8](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0108---2026-12-25) |
| `std.bignum`, `std.bignum_text` and `std.rational`: integers of any size and exact fractions | — | ✅ Shipped | v0.10.8 | [Change log of v0.10.8](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0108---2026-12-25) |
| `println`, `eprint` and `eprintln` with no import; a `let` takes a struct pattern | — | ✅ Shipped | v0.10.8 | [Change log of v0.10.8](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0108---2026-12-25) |
| `mindc --autodiff` through a counted loop | — | ✅ Shipped | v0.10.8 | [Change log of v0.10.8](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0108---2026-12-25) |
| `evidence_chain.origins` names the functions that an artifact does not hold; a program that can show a memory address is labelled `nondeterministic` | — | ✅ Shipped | v0.10.8 | [Change log of v0.10.8](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0108---2026-12-25) |
| On x86-64 Linux `mindc fmt` runs the formatter written in MIND | — | ✅ Shipped | v0.10.8 | [Change log of v0.10.8](https://github.com/star-ga/mind/blob/v0.10.8/CHANGELOG.md#0108---2026-12-25) |
| Native back end: the values of a struct, `Option` and `Result`, a `match` on an integer, `array<i64>` and `assert` | — | ✅ Shipped | v0.10.9 | [Change log of v0.10.9](https://github.com/star-ga/mind/blob/v0.10.9/CHANGELOG.md#0109---2026-12-31) |
| `mindc build --release` on the native back end writes faster programs with the same result, behind a second check of each rewrite | — | ✅ Shipped | v0.10.9 | [Change log of v0.10.9](https://github.com/star-ga/mind/blob/v0.10.9/CHANGELOG.md#0109---2026-12-31) |
| `abs`, `min`, `max`, `clamp`, `pow` and `gcd` with no import, on both back ends | — | ✅ Shipped | v0.10.9 | [Change log of v0.10.9](https://github.com/star-ga/mind/blob/v0.10.9/CHANGELOG.md#0109---2026-12-31) |
| `std.string_edit`, `std.string_text`, `std.string_utf8`, `std.string_f64` and `std.string_f64_parse`: text, numbers as text and back | — | ✅ Shipped | v0.10.9 | [Change log of v0.10.9](https://github.com/star-ga/mind/blob/v0.10.9/CHANGELOG.md#0109---2026-12-31) |
| `std.p256_ecdh`: the key exchange on the curve P-256; the TLS 1.3 client offers secp256r1 and X25519MLKEM768 | — | ✅ Shipped | v0.10.9 | [Change log of v0.10.9](https://github.com/star-ga/mind/blob/v0.10.9/CHANGELOG.md#0109---2026-12-31) |
| `mindc check` refuses a `break` outside a loop (`E2401`), two functions or two parameters of one name (`E2720`) and `true` or `false` as a name (`E1007`) | — | ✅ Shipped | v0.10.9 | [Change log of v0.10.9](https://github.com/star-ga/mind/blob/v0.10.9/CHANGELOG.md#0109---2026-12-31) |
| Warnings that name what release 0.11 refuses, such as `E1106` for two bit operators without parentheses; `mindc check --fix` writes these parentheses | — | ✅ Shipped | v0.10.9 | [Change log of v0.10.9](https://github.com/star-ga/mind/blob/v0.10.9/CHANGELOG.md#0109---2026-12-31) |
| A static musl file for x86-64 Linux, one macOS file for both processors, and build provenance for every release file | — | ✅ Shipped | v0.10.9 | [Change log of v0.10.9](https://github.com/star-ga/mind/blob/v0.10.9/CHANGELOG.md#0109---2026-12-31) |
| Rust edition | — | ✅ 2024 | v0.6.8 | `Cargo.toml` |

## Mindcraft (RFC 0007) — Fully Shipped

All six phases and the MINDCRAFT-001 keystone landed in mindc v0.6.8.
The self-hosting credibility ladder milestones to date: the language
self-hosts (v0.6.0 apex), the compiler **front-end** self-hosts (v0.6.1
fixed-point, extended to the native-ELF gate in v0.10.0), and the
Mindcraft developer tooling (`fmt`/`lint`/`check`) is written in pure
MIND (v0.6.8). This does **not** make the toolchain as a whole
self-hosted or Rust-independent — that is roadmap.

- Phase 1: `MindcraftConfig` manifest types in `Mind.toml` (`6526029`)
- Phase 2A: `mindc fmt` with `--check` / `--diff` / `--stdin` / `--fix` (`6e36fa3`)
- Phase 3: Lint rule infrastructure + glob `overrides` + `RuleRegistry` (`ccbaba9`)
- Phase 4: 5 named lint rules (`q16_overflow`, `unused_import`, `naming_convention`, `shadowing`, `trailing_whitespace`) (`5ff5367`)
- Phase 5: `mindc check` project driver — VCS-aware, JSON + LSP reporters (`1442a31`)
- Phase 6: `--fix` pipeline + CI integration + `.github/workflows/mindcraft.yml` (`15f9960`)
- MINDCRAFT-001 keystone: `pub` keyword preserved through AST and formatter (`1d988bd`)

Canonical spec: [`docs/rfcs/0007-mindcraft.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0007-mindcraft.md) in `star-ga/mind`.

## RFC 0008 (`mindc build` / `mindc test`) — 7/7 Phases Shipped

The cargo retirement track. 850-line spec at
[`docs/rfcs/0008-mindc-build.md`](https://github.com/star-ga/mind/blob/main/docs/rfcs/0008-mindc-build.md)
in `star-ga/mind`.

| Phase | Description | Commit | Status |
| ----- | ----------- | ------ | ------ |
| Spec | 850-line RFC | `20c3c1c` | ✅ Complete |
| A | `mindc build` single-crate orchestrator | `d5bb605` | ✅ Shipped |
| B | `mindc test` discovery + parallel runner | `9c8fb6f` | ✅ Shipped |
| C | Workspace support, topo sort, cycle detection | `267a9a6` | ✅ Shipped |
| D | External path deps + content-hash drift detection | `7117b2a` | ✅ Shipped |
| E | Git deps + `~/.mindenv/cache` + `Mind.lock` mandatory enforcement | `f27789f` | ✅ Shipped |
| F | Incremental compilation cache | `01fc039` | ✅ Shipped |
| G | KEYSTONE — bootstrap `mind` with `mindc build`, Cargo retirement | `faa6027` | ✅ Shipped |

Phase G landed in v0.7.0: `mindc build` compiles the entire MIND compiler and standard
library without Cargo on the critical path. Cargo remains in the repo only to host
the `mindc` binary itself until RFC 0010 delivers a pure-MIND libMLIR FFI (Phase G of
RFC 0010).

## Legend

_Status legend_: ✅ Stable • ⚠️ Needs updates • 🚧 Under active development • 📝 Drafts in progress.

If you are planning a contribution, please update this table as part of your pull request so downstream readers know what to expect from each section.
