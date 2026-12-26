# STARGA Commercial-Open Model

## Principle

Contract is OPEN (auditable, bit-identity verifiable). Optimized implementations of
commodity substrates are OPEN — the wedge claim must be publicly reproducible by any
third party. Protected layer captures ONLY the unbounded-future-IP layer that
competitors structurally cannot replicate: the agent-orchestration runtime internals,
non-commodity-substrate optimization, and the governed runtime kernel.

Substrate-business shape parallels:
- LLVM — open IR + open base lowering; commercial target-specific passes protected.
- Rust — open language + std; paid per-customer toolchain tuning and support.
- A typical model vendor — open API patterns and prompt formats; protected model artifacts.

STARGA's wedge is bit-identity-first cross-substrate. That claim has no commercial
weight if it cannot be independently verified. Therefore the commodity-substrate
implementations that prove the wedge are always open.

---

## Open Layer

This table identifies open interfaces and documentation. A public website can
publish those documents while keeping its website source repository private.

| Repo | Role | Why open | Canonical location |
|---|---|---|---|
| `mind-spec` | Language specification and RFC track | Spec must be auditable; wedge claim starts here | `star-ga/mind-spec` |
| `mind` (compiler + std) | `mindc` compiler; `std/` stdlib including `std/blas.mind`, AVX2 register-tiled Q16.16 GEMM, NEON dots, reference CUDA | Commodity-substrate impls prove the wedge; reproducibility is the proof | `star-ga/mind` |
| `mind-nerve` | Python binding + MCP wire layer | Commodity integration surface; drives adoption | `star-ga/mind-nerve` |
| `rfn-mind` | Recursive-function-network runtime | Wedge property: Q16.16 bit-identity gate across microarch | repository not public |
| `mind-inference` | MIND-native LLM inference pipeline | Wedge property: deterministic inference on open substrates | repository not public |
| `mind-mem` Python API | 107 registered MCP tools in release 5.0.3 + `.mind` config-dialect surface + Python client | Commodity API surface; open to prove governed-write moat exists | `star-ga/mind-mem` (API layer) |
| `mindlang.dev` | Public language website and documentation; its source repository is private | Public documentation remains available at mindlang.dev | [mindlang.dev](https://mindlang.dev) |

MIND-Mem release identity: [5.0.3 on PyPI](https://pypi.org/project/mind-mem/5.0.3/),
source `3226e4c7dcdfe2b9d0aaacc701b159bcc8c0fc78`. Its optional `mind-mem-4b`
model was trained on 83 tools; the 107-tool runtime inventory is a separate
capability. The released application runtime is Python with optional native
scoring; pure-MIND migration is in development. This release inventory does not
change the commercial boundaries proposed below.

---

## Protected Layer

Every surface listed here is closed-source commercial IP.

| Surface | Role | Why protected |
|---|---|---|
| `mind-runtime` backends for non-commodity substrates | Optimized kernels for Cerebras CS-3, future neuromorphic, optical, and customer ASICs | Unbounded-future-IP; replication requires the exact customer hardware — structurally non-reproducible by a competitor without the same chips |
| `mind-mem` fully-protected runtime kernel `.so` | Anti-debug (ptrace / IsDebuggerPresent / PT_DENY_ATTACH) + VM bytecode interpreter + encrypted strings + triple-redundant state + watchdog loop + binary integrity checks | The runtime kernel is the product; obfuscation enforces the governed-write contract at the binary layer |
| Agent-orchestration runtime internals | Orchestration engine, scheduling kernel, and governed session-memory substrate | The actual product; the orchestration architecture and session-memory substrate are the core differentiator |
| NikolaChess protected build | Chess engine with `mind-runtime` protection applied | IP-layered: protection binaries closed; the engine repository is not public at this time |
| Enterprise certified pipelines | Customer-specific deployment work, SLA attestation chains, regulated-industry governance profiles | Customer-specific; per-contract IP |

Note on `mind/std/blas`: AVX2 register-tiled Q16.16 GEMM and NEON dots live in the
open `mind` repo and stay there. Replicable by a competent team in months. The wedge
requires public verifiability. Future `mind-runtime/blas/<arch>/` tiers may be
protected if and only if they target non-commodity hardware (Cerebras / neuromorphic /
optical / customer ASICs). The commodity tier is never protected.

---

## Wedge Properties that Compose the Unbounded Moat

- **Cross-substrate bit-identity as a type property.** For the integer / Q16.16
  fixed-point path, AVX2 hash == NEON hash for the same workload on the proven CPU
  substrate set, enforced at the type level by `mindc`. Not a runtime assertion — a
  compilation guarantee. Scalar IEEE-754 `float64`/`f32` now compiles on the strict
  deterministic path (run-to-run bit-identical and verified byte-identical across x86_64 + ARM64 on real hardware: CPU measured).
  GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026).
  The specification requires `sum`, `mean`, `prod`, `dot`, `matmul` and `conv2d` to be bit-exact, each in its
  [order](spec/v1.0/ir.md#order-of-a-sum). Transcendental and GPU float (CUDA hash inclusion for every operation in
  STARGA's commercial MIND backends) determinism are on the roadmap.

- **Composable determinism.** RFC 0012 Phase C checks (determinism call-graph +
  target-name validity + q16-dtype rules) compose across the full pipeline. Each layer
  that adopts the Q16.16 dtype inherits the guarantee without re-proving it.

- **Evidence-chain unification (RFC 0016 + RFC 0019).** The three existing governance
  pipelines (MIND-Law Hash256/Hash512, mind-mem Ed25519 model\_signing, RFC 0011
  ReplayScheduler hash) converge onto a single mic@2.1 + MAP-key vocabulary. No
  competitor can claim this chain without reproducing the full RFC history.

- **The agent-orchestration runtime itself.** The orchestration runtime is not a
  feature — it is the product. It is protected not because it is secret but because it
  is the product of a multi-year architecture; a competitor cannot clone an
  orchestration runtime by copying a single repo.

- **Unified governance vocabulary.** MIND-Law + mind-mem + ReplayScheduler share a
  common proof-chain vocabulary. This vocabulary is load-bearing for regulated-industry
  buyers (right-of-integrity, chain-of-title, provable-original attestation). No one
  else has this vocabulary.

- **Multi-year mindc + std + spec coherence.** The specification, compiler, stdlib, and
  runtime are co-designed. Each RFC closes a loop between layers. This coherence is
  harder to replicate than any individual component.

---

## Classification Rule for New Repos

Every new STARGA repo is classified open or protected at creation. Apply the following
rule in order:

| Condition | Classification |
|---|---|
| (a) It proves a wedge property (bit-identity, determinism, evidence-chain) | **Open** |
| (b) It is a commodity-substrate implementation (AVX2, NEON, standard CUDA) | **Open** |
| (c) It is documentation, specification, or RFC text | **Open** |
| (d) It is the agent-orchestration runtime itself (orchestration layer or scheduling kernel) | **Protected** |
| (e) It captures optimization for non-commodity hardware (Cerebras / neuromorphic / optical / customer ASIC) | **Protected** |
| (f) It is customer-specific deployment or certified-pipeline work | **Protected** |

When a repo satisfies both (a) and (d), the agent-substrate clause (d) wins for the
internals; but any spec or protocol the substrate implements that satisfies (a) or (c)
is extracted and published separately.

---

## Open / Protected Boundary at `mind/std/blas` (Decision 2026-05-24)

**Stays fully open.**

Rationale:
- AVX2 register-tiled Q16.16 GEMM and NEON dots are replicable by a motivated team in
  months. Bounded IP is not worth the friction of a split repo.
- The wedge claim — cross-substrate hash identity (CPU measured: AVX2 hash == NEON hash today on the
  proven CPU set; GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026); CUDA hash inclusion for every operation in STARGA's commercial MIND backends is roadmap) — requires that third parties can run
  the commodity-substrate implementations and verify the claim themselves. A closed
  blas layer breaks the verifiability of the wedge.
- The moat is not in the commodity kernel. It is in the type-system guarantee that the
  hash identity is a compilation property, and in the non-commodity-substrate backends
  that are structurally hard to replicate.

Future path: if a `mind-runtime/blas/<arch>/` tier targets a non-commodity substrate
(Cerebras CS-3, a customer ASIC, a future neuromorphic chip), it may be protected under
rule (e) above. The commodity AVX2/NEON/reference-CUDA tier remains open regardless.

---

## Anti-Fragmentation Principle

Three governance pipelines exist today:

| Pipeline | Source | Hash / signing scheme |
|---|---|---|
| MIND-Law proof chain | MIND-Law proof chain module | Hash256 / Hash512 sealed-preimage |
| mind-mem model signing | mind-mem runtime kernel | Ed25519 model\_signing |
| RFC 0011 ReplayScheduler | `mind` RFC track | ReplayScheduler hash |

RFC 0016 (task #288) MUST unify these three onto a single `mic@2.1` + MAP-key
vocabulary, citing the MIND-Law proof chain as the parent vocabulary anchor.

**Never add a fourth governance pipeline.** Any new hash or signing scheme proposed for
a STARGA repo is either unified into the RFC 0016 track at design time, or it is
rejected. Fragmentation of the evidence chain destroys the unified-governance
value proposition.

---

## Related Specs

- RFC 0016 — evidence-chain unification (mic@2.1 + MAP key)
- RFC 0019 — governance vocabulary alignment
- RFC 0011 — ReplayScheduler hash (source pipeline for unification)
