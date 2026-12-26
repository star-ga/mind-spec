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

# Security and Safety (Normative)

This chapter specifies security properties, safety guarantees, and threat model considerations for MIND Core v1.0 implementations. It covers memory safety, deterministic execution, supply chain security, and operational security best practices.

## Scope and threat model

MIND targets **computational integrity** and **supply chain transparency** for Super Intelligence (SI) and machine-learning workloads. The primary threat model assumes:

1. **Untrusted inputs**: Model weights, activations, and configuration may come from untrusted sources
2. **Resource constraints**: Implementations may run in resource-limited environments (edge devices, serverless)
3. **Determinism requirements**: Training and inference must be reproducible for audit and compliance
4. **Supply chain risks**: Dependencies and runtime components must be verifiable

Out of scope:
- **Adversarial ML attacks**: Model evasion, poisoning, and backdoors are application-level concerns
- **Side-channel attacks**: Timing attacks, speculative execution vulnerabilities
- **Physical attacks**: Hardware tampering, fault injection

## Memory safety guarantees

### Core language safety

This section says what the language checks.

- **No pointer type**: the language has no pointer type and no null value. An address is an `i64` value that only a
  raw memory function gives or takes ([Raw memory](./memory.md#raw-memory)).
- **Raw memory is marked**: a call of a raw memory function stands only in a function declared with `#[raw_memory]` or
  `#[raw_memory(sealed)]`, or in a function of the standard library. Any other call MUST be refused at check time with
  [`E2501`](./errors.md#e2501-raw-memory-use-outside-a-raw-memory-function), and a wrong use of the attribute with
  [`E2502`](./errors.md#e2502-invalid-attribute); a function whose attribute `raw_memory` `E2502` refuses gets no
  `E2501`. A region block stands only in a function declared with the attribute (a function of the standard library
  also needs it), else `E2501`, except in a function whose attribute `raw_memory` `E2502` refuses
  ([Region blocks](./memory.md#region-blocks)).
- **The address rules are not checked**: in a raw memory function the program keeps the
  [address rules](./memory.md#address-validity). An implementation does not have to detect a read or a write
  through an address that is not valid, so a use after a free or a write outside a buffer in such a function is an
  error of the program that the language does not refuse, and this specification gives the value of such a read no
  meaning. A `#[raw_memory(sealed)]` function states that it keeps no address; an implementation does not check
  that statement.
- **Index functions stop**: an index function of the standard library that is not a raw memory function makes the
  [defined stop](./memory.md#the-defined-stop) when the index is outside the container
  ([Library functions that check](./memory.md#library-functions-that-check)).
- **Index bounds**: an index or a slice bound outside its axis is refused at check time or makes the defined stop
  at run time, by the rule of [Index bounds](./ir.md#index-bounds) (in [Tensor safety](#tensor-safety) below).
- **Containers**: a change of a container through a method call needs a `let mut` root; outside a raw memory use no
  container handle shows the old storage that the implementation released when the container needed more storage;
  and a use of a container after its explicit release is an error of the program
  ([Records and containers](./memory.md#records-and-containers)).

An implementation MUST refuse at check time the sources that this list names as refused, and MUST make the
defined stop where this list names it. This section claims no other check of memory use.

### Tensor safety

Tensor operations introduce additional safety considerations:

**Index bounds and shapes** ([Index bounds](./ir.md#index-bounds)):

No operation of the language gives an undefined value. An index or a slice bound that is outside its axis MUST be
refused at check time with [`E3011`](./errors.md#e3011-index-outside-its-axis) exactly when it is an integer literal
alone or after a unary `-` ([Literals](./lexical.md#literals)), with or without parentheses around it (one pair or
more), or, for a slice bound, any constant expression, and it is negative or the type gives the extent of the axis as a
number; every other index or slice bound that is outside its axis makes the [defined stop](./memory.md#the-defined-stop)
at run time with [`E6001`](./errors.md#e6001-out-of-bounds-index), and an implementation refuses no other index or slice
bound at check time for its value. On `a: [i64; 4]`, `a[4]`, `a[-1]`, `a[(4)]` and `a[0:2 + 3]` are refused at check
time, and `a[2 + 2]` and `a[i]` with `i = 4` pass the check and make the defined stop. A slice bound and a slice step in
a source are constant expressions ([Indexing a tensor](./shapes.md#indexing-a-tensor)). An index is outside its axis
when it is negative or not less than the extent of the axis, and a slice bound when it is negative or greater than the
extent. No bound is clamped, and no index counts from the end. A dimension of size 0 is valid (an empty slice gives
one); a negative dimension MUST be refused with [`E3006`](./errors.md#e3006-negative-dimension), and a negative
dimension that is known only at run time makes the defined stop, whose diagnostic names `E3006`.

**Numeric overflow**:
- Integer overflow wraps in two's complement, and an integer division or remainder by zero makes the
  [defined stop](./memory.md#the-defined-stop) ([Numeric precision](./stdlib.md#numeric-precision))
- Floating-point operations and comparisons follow IEEE 754 semantics (an arithmetic operator gives a NaN for a NaN
  operand, and an overflow gives an infinity), with the exceptions of
  [Numeric precision](./stdlib.md#numeric-precision); the bits of a NaN are the rule of
  [Canonical NaN](./types.md#canonical-nan)
- Implementations SHOULD warn on potential overflow in constant folding

### Runtime memory management

**Allocation failures**:
- Allocation and release are implementation-defined and MUST NOT break the deterministic execution model
  ([Responsibilities](./runtime.md#responsibilities))
- An allocation of a tensor that fails is a runtime error,
  [`E6004`](./errors.md#e6004-allocation-failure)

**Resource limits**:
- Implementations MAY enforce maximum tensor sizes, parameter counts, or memory budgets
- Limits MUST be documented and queryable at runtime
- Exceeding a limit of an allocation MUST result in the deterministic error
  [`E6004`](./errors.md#e6004-allocation-failure)

## Determinism and reproducibility

### Execution determinism

Given identical:
1. Canonical Core IR module
2. Input tensor values (bit-exact)
3. Runtime configuration (backend, precision)

For the **Q16.16 / exact-integer path** (Determinism Tier 3), implementations MUST produce **bit-exact identical** output values across:
- Multiple runs on the same hardware/OS
- Different compiler versions (within the same Core v1.x spec version)
- The advertised CPU substrate set (CPU measured: x86 and ARM, the path proven by the cross-substrate bit-identity gate). GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026)

This MUST is scoped to the Q16.16 / exact-integer path; each `f32`/`f64` sum that [Order of a sum](./ir.md#order-of-a-sum) names MUST have one order on every target (see [performance.md](./performance.md) Tier 3 for the two fixed-order kernels that carry committed hashes). Cross-substrate bit-identity of every operation in STARGA's commercial MIND backends is not claimed in general; the published result for one program is stated above.

These determinism rules cover a program that keeps the [address rules](./memory.md#address-validity); this
specification gives the value of a read through an address that is not valid no meaning.

Separately, **scalar** IEEE-754 `f64`/`f32` arithmetic (+ − × ÷ √) is lowered on the strict no-FMA path and is **bit-exact and run-to-run bit-identical** (across repeated runs on the same hardware/OS and across compiler versions within the same Core v1.x spec). Because these scalar operations are correctly-rounded under IEEE-754, cross-ISA scalar bit-identity (CPU measured: x86 == ARM) holds and is **verified on real hardware**: the `cross_substrate` gate confirms the scalar-`f64` arithmetic chain (`scalar-float-f64`) is byte-identical on x86_64 (AVX2) and ARM64 (NEON) (the gate's Lorenz workload, `lorenz-q16`, is integer Q16.16, not `f64`) — implementations MUST NOT introduce FMA-contraction, reassociation, or fast-math rewrites into this path, or substitute host library routines for user-defined functions (see [determinism.md](../../determinism.md) section 5). This scalar cross-ISA guarantee is scoped to scalar + − × ÷ √; for a sum see above. GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026); this result is for one program, not for scalar arithmetic on every operation of STARGA's commercial MIND backends. Two fixed-order strict `f32` kernels, a length-4093 dot product and a 64×64 matrix-vector product, carry committed matching AVX2 and NEON output hashes in the `cross_substrate` gate ([compiler RFC 0015 §5A.3](https://github.com/star-ga/mind/blob/main/docs/rfcs/0015-cross-substrate-bit-identity.md#5a3-committed-reference-hashes-the-load-bearing-constants), `c8efcf9a`); that is evidence for those two kernels, not a claim about other reductions. After v0.10.2 the gate also gained ten scalar-`f64` quantitative-finance workloads (`545ed80c`, `82e34947`; v0.10.3), each hashing one exported MIND kernel over eight fixed inputs, whose floating-point arithmetic is + − × ÷ and `sqrt` in fixed source order (some kernels also use comparisons, `max`, integer loop counts, and in the Monte Carlo kernel an integer LCG with integer-to-`f64` conversion), with committed equal AVX2 and NEON hashes whose NEON values the maintainers record as verified on aarch64 hardware. That is evidence for those programs only, on the compiled MLIR path only, and not for compiler-provided transcendentals.

**Non-deterministic sources** (randomness, timestamps, thread scheduling) are **prohibited** in Core v1 unless explicitly specified in the operation semantics.

### Build determinism

**Compiler determinism**:
- Given identical source and compiler version, `mind compile` MUST emit identical IR text
- MLIR lowering MUST produce deterministic output (instruction order, register allocation)
- Binary builds MAY vary due to timestamps or debug info but MUST have identical runtime semantics

**Compile-time evidence chains (RFC 0016)**:
- Implementations MAY emit an **embedded, tamper-evident** evidence-chain
  MAP epilogue (without a signature it shows a change by accident, or a change against a
  `trace_hash` that the reader got by another path) on the compiled IR carrying
  `evidence_chain.{determinism,schema,substrate,toolchain,trace_hash[,parent]}`
  ([schema number](./ir-stability.md#schema-number))
  and the shipped kind key `evidence_chain.trace_hash_kind`
- The `trace_hash` MUST anchor on the canonical `mic@3` bytes — `trace_hash = SHA-256(canonical
  mic@3 bytes)`, the full-fidelity binary `IRModule` (RFC 0016 GAP-1; re-anchored 2026-05-31 after a
  collision audit found `mic@1` text can drop function-body semantics, supersedes the original GAP-1
  `mic@1`-text rule); hashing on the `mic@1` textual or `mic@2.x` binary form is non-conformant
- **Signing status**: default emit is **unsigned** (`signature: absent`). Opt-in
  evidence signing (RFC 0016 Phase C), including the AND-combined
  ML-DSA-87 + SLH-DSA-SHAKE-256s hybrid, is **implemented in compiler v0.10.3**
  ([compiler PR #262](https://github.com/star-ga/mind/pull/262);
  v0.10.2 contains neither scheme) and is
  enabled only with both signing seeds — never signed-by-default. Unsigned
  artifacts stay byte-identical. Refer to the default chain as *tamper-evident*,
  never as a *signed-by-default* chain
- The production hybrid requires both public keys in the trust allowlist
  (`mindc verify --signer-pubkey`, repeated for each key). A missing signature
  leg or a trust allowlist containing only one leg MUST be refused. Ed25519
  and the historical Ed25519/ML-DSA-65 hybrid are permanently retired from
  signing and trust verification; inspection remains available. Standalone
  ML-DSA-65 is outside the production profile. These controls do not assert
  that published releases have been signed; release key custody and publication
  remain separate operational requirements ([compiler PR #262](https://github.com/star-ga/mind/pull/262)).
- (Clarifies the retirement above; the emitter-refusal and seed-handling
  requirements are additive, since specification 1.7.0.) A verifier MUST
  report a signature made under a retired scheme as retired, distinct from both a
  valid signature and an absent signature, and MUST NOT treat it as trusted,
  including when trusted keys are pinned. The report MUST name the scheme tag and
  identify it as a legacy, non-compliant scheme, so that a retired signature is
  never mistaken for a corrupted artifact; verification MUST NOT silently
  downgrade to an unsigned or weaker result. The verifier SHOULD still run the
  `trace_hash` check, so the artifact's bytes stay inspectable. An emitter MUST
  refuse, and write no artifact, when its signing configuration names a retired
  scheme, including when supported keys are also configured. An emitter MUST
  also refuse, rather than ignore, a configured signing seed that is malformed
  (not valid UTF-8, not ASCII hex, or of the wrong length), and MUST NOT echo
  the seed in its diagnostic. For trust verification this supersedes the
  scheme-support statements of
  [mic@2.1 Appendix A.2](../mic/mic2.1-spec.md#a2-crypto-agility-historical).
- **Reference status (informative, released in v0.10.3).** Compiler PR #262
  commits `83bebf39`, `2b8d5e2e` and `9881cb91` (all in v0.10.3, none in v0.10.2) implement
  the bullet above in `mindc`. `mindc verify` prints
  `signature:        retired (ed25519)` or
  `signature:        retired (hybrid-ed25519-ml-dsa-65)` and exits 1. With
  `MIND_EVIDENCE_ED25519_KEY` present, `mindc --emit-evidence` exits 1 and writes
  no artifact, whether or not supported keys are also set. Unsigned output stays
  byte-identical to the committed reference artifact. The retired status is in v0.10.3 and later; the
  published v0.10.2 artifact has no retired status. Published
  releases remain unsigned. The reference names the tag and says the artifact is
  structurally intact, but its report does not yet use the words legacy or
  non-compliant; that wording is a pending compiler change.
- A signed artifact can prove authorship relative to its pinned keys.
  An unsigned artifact only proves the
  `trace_hash` still matches the hashed mic@3 body
  ([what a reader checks](./ir-stability.md#what-trace_hash-covers-and-what-a-reader-checks))

**What the signature covers and which key is trusted** (mindc 0.10.8):
- The signed bytes are: `trace_hash` (32 bytes), ULEB128 length and bytes of the
  `signature.scheme` tag, ULEB128 count, then each epilogue entry except
  `signature.*` and `evidence_chain.trace_hash`, in key order, encoded as in the
  epilogue (ULEB128 key length, key, value tag, value). Both legs sign these bytes.
- The public keys are not part of the signed bytes. They travel in the artifact. A key
  that travels in the artifact is never a trusted key. Trust comes from the reader's own
  list (`--signer-pubkey` or `MIND_EVIDENCE_VERIFY_PUBKEYS`), which holds both keys.
- With no list, a valid signature shows only that the signature fits the entries. It
  does not show who signed.
- An artifact with every `signature.*` entry removed reads as unsigned. A reader that
  needs a signature pins the keys or uses `--require-signed`.

**Dependency pinning**:
- Projects SHOULD use lock files (e.g., `Cargo.lock`) to pin exact dependency versions
- Supply chain audits MUST verify cryptographic hashes of all dependencies against
  values that the project keeps (a lock file), not against values that arrive with the
  file

### Reproducible training

For gradient-based training:
- **Identical initialization** + **identical data order** + **identical hyperparameters** → identical trained weights
- Implementations MUST document sources of non-determinism (such as GPU atomics); none of them changes the [order of a sum](./ir.md#order-of-a-sum)
- Deterministic mode SHOULD be available even if it sacrifices performance

## Supply chain security

### Dependency verification

**Compiler dependencies**:
- All transitive dependencies MUST be auditable via tools like `cargo-deny` or `npm audit`
- Security advisories (CVEs) MUST be addressed within 30 days for high-severity issues
- Unmaintained dependencies SHOULD be replaced or vendored

**Runtime dependencies**:
- Minimal runtime (no_std mode) SHOULD have zero dependencies
- Standard runtime MAY depend on BLAS/LAPACK but MUST document versions
- GPU runtimes MAY depend on CUDA/ROCm but MUST verify driver compatibility

### Cryptographic integrity

**Package signing**:
- The official release-signing policy requires **ML-DSA-87 AND
  SLH-DSA-SHAKE-256s**. Both signatures MUST verify for the same release
  descriptor and the exact authorized pair of role-tagged public keys.
  A missing leg, unsupported scheme, invalid signature, or unauthorized pair
  MUST reject the release. There MUST NOT be a single-signature fallback.
- A trusted release identity MUST bind both public keys, their algorithm roles,
  and the release-signing purpose. Rotation MUST authorize complete pairs;
  independently allowlisting old and new component keys MUST NOT authorize
  a new pair assembled from different identities. Revoked pairs MUST reject.
- The signed descriptor MUST bind the repository, release tag, source commit,
  target, archive basename, byte length, build recipe and dependency lock
  identity. It MUST bind the external archive with SHA-512. A compatibility
  SHA-256 checksum MAY accompany it but MUST NOT replace this binding.
  Checking a descriptor's own signature or IR-body hash alone does not verify
  the archive. The verifier MUST check the supplied archive and the caller's
  expected release identity, tag and target against the signed fields.
- A signed release manifest MUST identify the complete expected platform-asset
  set. Missing, extra, duplicate or mismatched assets MUST block publication.
  Publishing an unsigned subset after signing or verification fails is forbidden.
- The public trust anchor MUST be distributed through the official repository
  and `mindlang.dev`, with a documented bootstrap, rotation and revocation
  procedure. Merely downloading a key beside an archive does not establish trust.
  Private signing keys MUST remain outside the publication job and public
  repositories. Verifiers MUST use explicitly trusted identities and MUST NOT
  silently expand trust from ambient environment settings.
- Users SHOULD verify releases before installation using a verifier obtained
  through an independent trusted path. An executable taken only from the
  unverified archive MUST NOT serve as its own trust bootstrap.

This policy replaces the earlier PGP/minisign requirement. Artifacts signed
under a retired scheme remain inspectable, but a verifier reports such a
signature as retired and never accepts it as a trusted signature, for releases
or for ordinary artifacts.

**Implementation status (2026-11-23):** the reference compiler has opt-in
hybrid evidence-signing capability and Linux CI controls since v0.10.3
(not in v0.10.2). Production release-key
custody, public trust anchors, the bound release-descriptor workflow and
independent release replay remain open. Existing archive-plus-checksum releases
MUST NOT be described as signed releases or as satisfying this policy.
Since v0.10.4 each release archive also holds `std/`, `stdlib_manifest.txt` and a `SHA256SUMS` file;
`SHA256SUMS` lists the sha256 of the files under `std/` and of the manifest, not of the archive or the
binary, and it is not a signature. The `<asset>.sha256` file covers the archive.
See the reference [operational signing roadmap](https://github.com/star-ga/mind/blob/main/docs/roadmap.md).
Normative algorithm references are [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)
and [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final); choosing those algorithms
does not itself establish validation of a cryptographic module.

**Reproducible builds**:
- Official binaries SHOULD be reproducible from tagged source + build environment spec
- Build environments (Docker images, CI configs) MUST be versioned and archived
- Community verification SHOULD be encouraged via independent rebuild audits

### Model provenance

**Weight integrity**:
- Pretrained models SHOULD include SHA-256 checksums
- Model zoo packages SHOULD be signed by authors
- Implementations MAY support model watermarking for tamper detection

**Training metadata**:
- Models SHOULD embed training metadata (MIND version, data hash, hyperparameters)
- Metadata format SHOULD follow the model card specification. Based on recent research.

## Operational security

### Sandboxing and isolation

**Process isolation**:
- MIND programs run as standard user processes (no root/admin required)
- File system access SHOULD be limited to explicitly granted paths
- Network access SHOULD be opt-in (not required for computation)

**Resource limits**:
- Implementations SHOULD respect OS-level resource limits (ulimit, cgroups)
- Runaway computations (infinite loops, exponential memory growth) SHOULD be detectable
- Timeout mechanisms MAY be provided for inference workloads

### Input validation

**Untrusted IR**:
- Implementations MUST verify IR modules before execution (canonicalization, type checking)
- Malformed IR MUST NOT cause crashes, memory corruption, or code execution
- Verification failures MUST surface as E4xxx errors with safe error messages (no sensitive info leaks)

**Untrusted weights**:
- Loading weights from disk/network MUST validate tensor shapes and dtypes
- Checksum mismatches SHOULD abort loading with clear error messages
- Implementations MAY support encrypted weight storage (AES-256, ChaCha20)

### Side-channel mitigations

**Timing channels**:
- Constant-time operations are NOT guaranteed by Core v1 (future work)
- Implementations targeting security-critical applications SHOULD document timing variability
- Differential privacy practitioners SHOULD add noise to mitigate timing leaks

**Cache channels**:
- No guarantees against cache-based side channels (speculative execution, etc.)
- Users requiring isolation SHOULD use OS/hardware defenses (kernel page-table isolation, memory encryption)

## Error handling and fail-safe

### Error message safety

**Information disclosure**:
- Error messages MUST NOT leak sensitive values (tensor data, weights, biases)
- Diagnostic spans SHOULD include source locations but NOT full tensor contents
- Stack traces MAY include function names but SHOULD NOT expose internal state

**Error recovery**:
- Errors MUST leave the runtime in a consistent state (no partial updates)
- After an error, subsequent operations SHOULD be safe (no use-after-error)
- Implementations MAY provide transaction-like semantics (all-or-nothing execution)

### Panic safety

In Rust implementations:
- **Panics are bugs**: Normal errors MUST use `Result<T, E>`, not `panic!`
- Panics MAY occur for unrecoverable internal invariant violations
- Panics MUST NOT be observable as undefined behavior: a panic leaves the memory safety of the implementation
  itself intact

In other language implementations:
- Equivalent exception/error handling semantics MUST preserve the memory safety of the implementation itself
- Unhandled exceptions SHOULD terminate cleanly (no resource leaks, corrupted state)

These rules are about the implementation. What the language checks in a MIND program is
[Core language safety](#core-language-safety).

## Security advisories and disclosure

### Vulnerability reporting

Security issues SHOULD be reported by one of these private ways:
- First choice: a [private report on GitHub](https://github.com/star-ga/mind/security/advisories/new) in the repository of the compiler. It also
  takes reports about the specification.
- Second way: an email to security@star.ga.

**Disclosure timeline**:
1. **Day 0**: Report received, acknowledged within 3 business days
2. **Day 1-14**: Triage and fix development
3. **Day 14-30**: Coordinated disclosure to package maintainers
4. **Day 30+**: Public advisory with CVE, patch release

### Security updates

**Patch releases**:
- Security fixes MAY be backported to prior minor versions (v1.x → v1.x-1)
- Patch version bumps (v1.0.3 → v1.0.4) SHOULD be ABI-compatible
- Users SHOULD monitor release notes and apply security updates promptly

**End-of-life policy**:
- Each minor version receives security updates for **12 months** after release
- After EOL, users MUST upgrade to receive security fixes
- LTS versions (if designated) receive **24 months** of support

## Compliance and certification

### Regulatory considerations

**Export controls**:
- MIND is open-source and generally not subject to export restrictions
- Users deploying cryptographic features SHOULD review local regulations
- SI model training and inference may be subject to sector-specific rules (medical, financial)

**Privacy regulations**:
- MIND does not collect telemetry or user data by default
- Implementations adding telemetry MUST comply with GDPR, CCPA, etc.
- Model training on personal data MUST follow data protection best practices

### Audit trails

**Deterministic logs**:
- Implementations MAY provide structured logging for audit purposes
- Logs SHOULD include: IR hash, input data hash, hyperparameters, output hash
- Logs MUST NOT include sensitive data (raw tensors, model weights) unless explicitly enabled

**Compliance documentation**:
- Safety-critical deployments SHOULD maintain:
  - Build provenance (source commit, compiler version, dependencies)
  - Test results (conformance suite, validation accuracy)
  - Deployment metadata (runtime version, hardware config)

## References

- [Secure Rust Guidelines](https://anssi-fr.github.io/rust-guide/)
- [SLSA Supply Chain Framework](https://slsa.dev/)
- [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework)
- [OpenSSF Best Practices](https://bestpractices.coreinfrastructure.org/)

## Future work

Areas not covered in Core v1.0 but under consideration:

- **Formal verification**: Proof-carrying code for safety-critical deployments
- **Secure enclaves**: Integration with SGX, TrustZone, or confidential computing
- **Homomorphic encryption**: Privacy-preserving inference on encrypted data
- **Federated learning security**: Secure aggregation, differential privacy
