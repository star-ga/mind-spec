# Research roadmap

## Deferred research: numerical compatibility conformance (2026-11-29)

Status: Proposed; implementation and validation pending.

Owned work: conformance vectors for generic tensor and numeric primitives, after the compiler has them. Core v1 stays frozen. A normative change goes through the RFC process. Documentation only. No implementation, training, spend or deployment is authorized. Existing priorities and maintainer approval gates are unchanged. Based on recent research (verify claims, revision and artifact rights before reproduction).

Acceptance: pinned versions and fixtures, held-out controls where applicable, measured results and negative cases; no promotion without existing independent gates; record unsupported and blocked cases explicitly.

## Hardware design intelligence and verification research (2026-11-30)

Status: Proposed; implementation and validation pending.

Owned work: Generic capability-description semantics, versioning and target capability compatibility, written as declarations in the existing capability and effect classes. No canonical device representation, no device opcode and no format bump (RFC 0027 section 0.2 of the compiler repository). Frozen Core v1 unchanged; normative changes through existing RFC process. The device capability and effect classes of spec/v1.0/mhs-future-profile.md and the rules of spec/v1.0/versioning.md are the homes of this work. This entry adds no second descriptor model. Documentation only; no implementation, procurement, fabrication, deployment or live actuation is launched by this entry. Existing priorities and gates are unchanged. Based on recent research (verify claims, revision and artifact rights before reproduction).

Acceptance: pinned public or synthetic fixtures, exact provenance, reproducible local checks, planted defects and negative cases; explicit unsupported/NOT_RUN; no promotion without existing gates. Fixtures for external services are public or synthetic; no proprietary data leaves the project. Content from external services is treated as untrusted; there is no automatic OAuth and no writes to external services.

## Verified native computation and research quality (2026-11-30)

Status: Proposed; implementation and validation pending.

Owned work: Existing priorities, rights, budget and maintainer approval gates prevail. No implementation or training is launched by this documentation update. Generic typed numeric and tensor semantics, versioned compatibility and deterministic fixtures; Core v1 unchanged, normative changes via existing RFC process. This is the conformance work of the entry of 2026-11-29 above: one set of vectors, no second set.

Acceptance: pinned fixtures, independent reference, matched budgets where applicable, negative tests, explicit unsupported outcomes; preserve required license notices and confidentiality. No duplicate subsystem or promotion without existing gates.

## Seeded parallel numerical conformance (2026-12-01)

Status: Proposed; implementation and validation pending.

Owned work: This entry extends the deferred generic numerical compatibility work above; frozen Core v1 and the RFC process remain authoritative. Specify candidate conformance vectors for pure explicit seeded operations, fixed ordering/tie-break, collision behavior, shape constraints, overflow and error semantics, separate entropy effect. Distinguish strict exact from approximate numeric profiles and qualified target sets. Inventory existing normative semantics before any RFC. The homes are determinism.md section 4 (parallel execution) and section 6 (explicit randomness, the counter-based generator of that section). No model-specific types or normative change through roadmap alone. Implementations remain in owning compiler/runtime; no private dependency.

Acceptance: Test canonical vector encoding, duplicate indices, invalid shape, all-masked, the cross-target result on CPU, GPU, TPU and NPU (strict exact profile: the same SHA-256, and a substrate with no run record is UNVERIFIED) and unsupported profile rejection.

## Normative text for compact layout, numbers, parallel loops and checked claims (2026-12-01)

Status: Proposed; implementation and validation pending.

Documentation only. No text of this section is normative until the RFC process accepts it. Core v1 stays frozen. Each entry follows an entry of the compiler roadmap and changes no shipped behaviour. No performance claim. Based on recent research. Existing priorities, release gates and maintainer approval gates do not change.

Shared acceptance: each new rule has a fixture that the compiler must accept and a fixture that it must reject. Each format and each table has a version name. A change of a constant, a width or a tree is a new version. Each byte result has the same SHA-256 on CPU, GPU, TPU and NPU. A substrate with no run record counts as unverified. A changed result byte fails the check. No address and no clock value enters a hash.

### Packed image format (2026-12-01)

Status: Proposed; implementation and validation pending.

It follows the compiler roadmap, section "Compact layout, scope allocation and checked claims (2026-12-01)".

Owned work: a format chapter for the packed record log, the pool links and the image check. The format has its own magic value and the version name packed@1. It is not the mic@3 format, and no mic@3 byte changes. The chapter fixes the field kinds, little-endian bytes, zero for unused bytes and the form of nested records. It fixes the link forms and the order of the checks. A check comes before the first store. The chapter lists the refusal codes of the image check. A registry row names the owner and the consumers.

Acceptance: a round-trip corpus and a negative corpus. The negative corpus has one vector for each malformed class. One reader and one writer pass both corpora. A mutant of the check fails at least one vector. The image bytes have the same SHA-256 on CPU, GPU, TPU and NPU at each load address.

### Value rule for parallel loops (2026-12-01)

Status: Proposed; implementation and validation pending.

It follows the compiler roadmap, section "Deterministic numbers, parallel loops, trap records and library base (2026-12-01)".

Owned work: a normative section for the data-parallel entry points, with the version name par@1. The home of parallel execution stays section 4 of determinism.md, and this section is the value rule inside it. It fixes the leaf size and the combine tree. Each leaf writes only its own slot. The worker count is an input and changes time only. A float reduction has the bytes of the single-thread tree for each worker count. All leaves complete, and the stop of the lowest leaf index is the result. No value passes through a queue. A change of the leaf size or of the tree is a new version.

Acceptance: a reference tree evaluator gives the expected bytes for each test length. The fixtures cover lengths at and around each leaf boundary, and worker counts above the leaf count. A fold in completion order fails the fixtures. The bytes have the same SHA-256 on CPU, GPU, TPU and NPU.

### Integer, conversion and evaluation-order table (2026-12-01)

Status: Proposed; implementation and validation pending.

It follows the compiler roadmap, section "Deterministic numbers, parallel loops, trap records and library base (2026-12-01)".

Owned work: a normative chapter with one result for each cell of a table. The cells cover each integer operator at each width, shift counts, division by zero and the smallest value divided by minus one. They cover conversion from float to integer for NaN and out-of-range inputs. They cover the rounding of a decimal literal to f32. They fix the evaluation order of operands, arguments and fields. They state one language size limit. The table keeps each result that section 1 of determinism.md pins today. When an engine cannot compute a cell, the table marks the cell refused, with a code. A cell that would change a shipped result is not part of this entry. It needs a new version and its own RFC.

Acceptance: each cell has a conformance fixture with one expected result. A matrix lists, for each cell, the engines and the optimization levels that agree. The count of cells with no fixture falls to zero. Each row has the same SHA-256 on CPU, GPU, TPU and NPU.

### Fused operation rule in the float determinism text (2026-12-01)

Status: Proposed; implementation and validation pending.

It follows the compiler roadmap, section "Deterministic numbers, parallel loops, trap records and library base (2026-12-01)".

Owned work: an amendment of RFC 0022 and of the float section of determinism.md. The strict tier allows a fused multiply-add only through one named fused operation. That operation gives the correctly rounded fused result on each substrate. If a substrate cannot give it, the strict path refuses the program. No estimate instruction is on the strict path. The text also states the rule for a function with versions. Each version gives equal bytes. The first versions are exact integer kernels.

Acceptance: a verifier fixture holds a fused instruction and no call of the named operation, and the verifier refuses it. Known fused-against-unfused values give one result each. Each version of a function gives the same bytes. The results have the same SHA-256 on CPU, GPU, TPU and NPU.

### Trap site record and structured diagnostic formats (2026-12-01)

Status: Proposed; implementation and validation pending.

It follows the compiler roadmap, section "Deterministic numbers, parallel loops, trap records and library base (2026-12-01)".

Owned work: two format sections, trapsite@1 and diag@1. They stand in the error chapter and in the defined-stop section of the memory chapter. The trap site record is a fixed line that the stop writes to standard error. It holds the exit status 77 and a site number. A table in the build record maps the site number to file and line. A stop inside the standard library names the calling line. The record text enters no hash. A structured diagnostic holds the code, the span, the reason class, the fix class and the edits. The error chapter defines the fix class and the edits. The reason class is new. The text form and the structured form hold the same facts.

Acceptance: each error fixture has a structured form that agrees with its text form. A planted stop inside a standard-library function names the calling line. The exit status stays 77, and the result hashes do not change, on CPU, GPU, TPU and NPU.

### Standard-library sections for the leaf modules (2026-12-01)

Status: Proposed; implementation and validation pending.

It follows the compiler roadmap, section "Deterministic numbers, parallel loops, trap records and library base (2026-12-01)".

Owned work: sections of the standard-library chapter for the leaf modules. They cover bit functions, a word hash, byte and text views, a checked binary cursor, base64 and a streaming JSON reader. The hash gets fixed constants and the version name hash@1. A changed constant is a new version. The seeded generator is not a new one. It is the one counter-addressed seeded draw generator of the compiler standard library, with the version name rng@1 and one key schema. Its vectors stand in the section "Seeded parallel numerical conformance (2026-12-01)" of this file. This entry adds no second generator and no second set of vectors. The map section gets a note. Lookup may use an index. Iteration order stays insertion order, and no per-process seed exists. The intrinsic table gets rows for new system calls. Each section says planned until its module ships.

Acceptance: known-answer vectors for the hash. The vectors of the generator are those of the section named above. The vectors have the same SHA-256 on CPU, GPU, TPU and NPU. A map test shows equal iteration bytes with and without an index. Each new intrinsic row has a signature and a refusal rule.

### Proof forms for checked functions (2026-12-01)

Status: Proposed; implementation and validation pending.

It follows two sections of the compiler roadmap. They are "Compact layout, scope allocation and checked claims (2026-12-01)" and "Deterministic numbers, parallel loops, trap records and library base (2026-12-01)".

Owned work: a normative list of the proof forms that each compiler version must prove for a marked function. Acceptance of a program depends on the written forms. It never depends on the strength of an optimizer. The chapter also names the keys of the claims report, with the version name census@1. They are the remaining checks for each kind, purity, the termination class and the stack bound for each root. The keys stay outside the reserved evidence key families. The attribute table gets the marks. A new error code covers a refusal.

Acceptance: one accepting fixture and one rejecting fixture for each proof form. The rejecting fixture names the missing fact. A test shows that the key family never uses a reserved evidence prefix. The attribute check and the error code check pass.

### One rejection fixture for each rule (2026-12-01)

Status: Proposed; implementation and validation pending.

It follows the compiler roadmap, section "Deterministic numbers, parallel loops, trap records and library base (2026-12-01)".

Owned work: an inventory of the normative rules, with a stable identifier for each rule. Each rule gets at least one fixture that the compiler must reject, with the expected diagnostic code. The conformance report lists the rules that have no fixture. The corpus keeps its YAML form.

Acceptance: the count of rules with no fixture is in the conformance report, and it falls to zero. The count never rises. A planted rule with no fixture turns the report red.

### Export lifecycle in the foreign-function section (2026-12-01)

Status: Proposed; implementation and validation pending.

Design text only. It follows the entry "Export lifecycle for native libraries (2026-12-01)" in the compiler roadmap, section "Deterministic numbers, parallel loops, trap records and library base (2026-12-01)". That entry is the single home of the lifecycle rule, and this section repeats its words.

Owned work: a lifecycle section in the foreign-function chapter for an exported library. Initialization runs one time. A second initialization is a refusal with a fixed status, and it does not run the initialization again. Re-entry and a call from a second thread are refusals with fixed statuses. Exit permits a reload. The section lists the reserved names. An extern declaration states whether its code is thread-safe. The section adds no new syntax. It follows the compiler RFC on library emit.

Acceptance: fixtures for a second initialization, a re-entry, a call from a second thread and a reload. Each refusal has a fixed status, and the status of a second initialization is the same on CPU, GPU, TPU and NPU. A substrate with no run record is UNVERIFIED. A test shows how native admission treats an extern declaration that has no call.

## Hardware capability and guarded shape conformance (2026-12-03)

Status: Proposed; implementation and validation pending. Existing technical, native maturity and release gates remain in force.

Extend existing capability/effect semantics and numerical profiles via established RFCs; no second device representation, opcode or mandatory backend. Specify capability/version compatibility, exact versus approximate profiles, fixed reduction order or exact bounded accumulation, guarded dimensions, masks and refusal on unsupported operations. Functional identity separate from physical placement and telemetry; frozen Core v1 unchanged. Acceptance: pinned invalid shape, tail/all-masked, overflow, unsupported precision and version mismatch vectors; compare admitted targets, unrun targets UNVERIFIED; no normative change via roadmap alone.

## Immutable storage and ternary numerical conformance (2026-12-03)

Status: Proposed; implementation and validation pending. Existing technical and release gates remain in force.

Extend existing capability and numeric profiles through RFCs: immutable storage identity, write refusal, permitted operations, ternary encoding, widened accumulation, rounding and exact versus approximate equivalence. Frozen Core v1 unchanged. Acceptance: invalid encoding, overflow, signed minima, grouping, incompatible capability and write attempts; unrun targets unverified.

## Encrypted computation semantics (2026-12-03)

Status: Proposed; implementation and validation pending. Extend existing RFC and capability/numerical profile processes, without changing frozen Core v1 through roadmap text alone. Define typed ciphertext domains, public versus secret operands, parameter/key compatibility, permitted operations, modulus/scale/level and noise bounds, exact decrypted integer semantics versus declared approximate tolerances, explicit unsupported-operation refusal and authorized trust-boundary transitions. Secure production encryption randomness is not a deterministic replay input. Canonical public execution plans and evidence may be reproducible without requiring ciphertext identity. No claim of confidentiality from numerical determinism alone.

Acceptance: pinned independent reference vectors for compatible/incompatible profiles, malformed operands, level/noise exhaustion, overflow, unauthorized disclosure, unsupported operations and explicit refusal; separate cryptographic security assumptions from mathematical correctness and backend conformance. Require independent review and existing release gates; untested targets remain UNVERIFIED.


## SHA-512 qualification and hash agility (2026-12-04)

Status: BACKLOG / NOT_RUN. Core v1 remains frozen; normative changes require existing RFC and registry-owner approval. Pure MIND for new conformance implementation and tooling.
- [ ] Coordinate with compiler-owned evidence profile registry on full SHA-512 algorithm identifiers, 64-byte digest encoding, domain separation and authenticated version transitions; distinguish SHA-384 and SHA-512/256. Do not introduce competing scheme identifiers.
- [ ] Define cross-implementation conformance vectors for legacy SHA-256 and proposed SHA-512 profiles, unknown algorithms, width mismatch, ambiguous serialization, downgrade and mixed-version replay.
- [ ] Gate normative changes on independent cryptographic review and interoperability; no retroactive identity changes, protocol substitutions or production migration authorized.

## Pure-MIND native UI and deterministic rendering (2026-12-04)

Status: BACKLOG / NOT_RUN. PNUI-2: Define generic versioned geometry, pixel format, color/alpha, rounding, event order/effects and capability profiles via existing RFC process; frozen Core v1 unchanged. Separate exact canonical scene/event/pixel contracts from platform presentation and visual tolerance. Gate independent vectors for clipping, overflow, invalid formats, rounding and unsupported capabilities.

All new implementation, tests, verification and tooling, adapters and shims exclusively Pure MIND; missing native/compiler capabilities are prerequisites. Exact profiles require identical SHA-256 on CPU, GPU, TPU and NPU where applicable; unrun/unsupported targets UNVERIFIED. Existing priorities, owner, security and release gates prevail. No spending or deployment authorized.


## Cryptographic agility and evidence continuity (2026-12-05)

Status: BACKLOG / NOT_RUN. Extend existing PQC, hash agility and security work; all new implementation and tests Pure MIND. Existing security review and release gates prevail. No production migration authorized.

Own RFC/conformance for authenticated algorithm and parameter identifiers, digest widths, canonical preimages, key epochs, verification-policy versions and mixed-version renewal links. Core v1 stays frozen. Define unknown/deprecated/refused profiles and independent vectors for malformed serialization, downgrade, missing signature leg and legacy readback. No implicit normative change.


## Exact algebra semantics review (2026-12-05)

Status: PROPOSED / NOT_RUN — owner-review intake. Public reference: https://www.alphaxiv.org/pdf/2612.exotic-four-spheres-khovanov-homology; verify revision, rights, claims and exact scope before use. External theorem claims not admitted.

Generic public engineering intake: review normative semantics for exact coefficient arithmetic, sparse representations, deterministic matrix operations and resource bounds only when concrete compiler or library gaps require specification. Preserve frozen core and RFC gates. No domain-specific theorem checker or topology engine. Test ambiguity, overflow, ordering and unsupported backends.

Worker: inspect HEAD, identify concrete gap, record ADOPT / MERGE / DEFER / REJECT with evidence, owner, prerequisites and rationale. Existing priorities, compiler-first, security, release and budget gates prevail. Implement only eligible authorized Pure-MIND work; independently test/debug/verify and commit. NOT_RUN alone is not a blocker. Documentation only; no training, spending, deployment or publication authorized.


## Machine-native program synthesis and verified evolution (2026-12-05)

Status: proposed / NOT_RUN. Research intake; no implementation or release claim.

Own versioned semantic contract for direct canonical IR construction, restricted domain profiles and typed learned-function boundaries: types/shapes, effects, capabilities, budgets, determinism, proof obligations and operation/version IDs. Define conformance vectors for malformed IR, invalid state transitions, ambiguous constraints and rejected capabilities. Distinguish static refinements from runtime obligations; test backward compatibility and false rejection. Preserve frozen Core v1 and existing RFC gates; no alternative canonical encoding or independent compiler.

Worker: inspect HEAD, reconcile existing work, record ADOPT / MERGE / DEFER / REJECT with rationale and prerequisites; preserve active priorities and existing approval gates. Eligible native work Pure MIND; independently verify before promotion. No training, spend, deployment or publication authorized.


## Deterministic epistemic intelligence — EpICL research (2026-12-05)

Status: PROPOSED / NOT_RUN. Reference: https://arxiv.org/abs/2612.04473 ; https://github.com/ElSacho/EpICL . Tabular findings do not establish generalization. Pin source/version and code/data/weight rights separately.

Own typed versioned contracts for conditional-law/posterior representation, latent vs observation intervals, joint draws, epistemic/aleatoric/total decomposition only when finite moments exist, assumptions, calibration scope, unsupported/OOD status and indexed sampler/numeric profile. Conformance vectors include invalid covariance, incompatible context, nonfinite moments, stale calibration and unsupported target. Preserve frozen core/RFC; no normative change without approval.

Worker: inspect HEAD, reconcile overlapping contracts, record ADOPT / MERGE / DEFER / REJECT with evidence and prerequisites; preserve existing priorities and compiler/security/release gates. Eligible native work Pure MIND; independently verify, test/debug and commit eligible authorized work only. No new training, spending, deployment or publication authorized.


## Adaptive memory routing — Ark research extension (2026-12-05)

Status: BACKLOG / NOT_RUN. Reference: https://arxiv.org/abs/2612.06276 ; https://github.com/goombalab/ark . Pin upstream revision and artifact rights before reuse; reported results are not native results.

Own typed versioned generic sparse routing and recurrent state contracts: stable tie/order and indexed randomness, masks/segments, finite budgets/capacity, numeric profile, committed-prefix/state identity, explicit unsupported conditions and transaction obligations. Conformance vectors for invalid indices, empty branches, stale epochs and rejected speculative writes; frozen core and RFC gates remain, no model-specific semantic registry.

Worker: inspect HEAD, reconcile existing work, record ADOPT / MERGE / DEFER / REJECT with evidence and prerequisites; existing priorities and compiler/security/release gates prevail. Eligible native work Pure MIND; independent oracle and test/debug/verification before promotion. NOT_RUN alone is not a blocker for eligible authorized work. No training, spend, deployment or publication authorized.


## Governed capability filesystem — MCPFS research extension (2026-12-05)

Status: BACKLOG / NOT_RUN. Reference: https://github.com/openai/mcpfs . Pin revision, license and dependency rights; demonstration results are not native results.

Own normative typed resource/catalog/snapshot/invocation/outcome contracts: versioned opaque IDs, schema/content digests, exact vs normalized bytes, actor scope and effect metadata, stable ordering, bounded pagination, handle epoch, explicit not-dispatched/unknown/known outcome semantics. Conformance vectors for collision, stale/revoked handle, missing schema, duplicate request and ambiguous remote effect. No claim of exactly-once or arbitrary rollback; preserve frozen core and RFC process.

Worker: inspect HEAD, reconcile overlap, record ADOPT / MERGE / DEFER / REJECT with evidence, owner and prerequisites; existing compiler, security, release and budget gates prevail. All new implementation, tests, verification, tooling, adapters and shims Pure MIND; independent references only. NOT_RUN alone is not a blocker for eligible authorized work. No training, spend, deployment or publication authorized.


## Exact polynomial and interval semantics review (2026-12-05)

Status: PROPOSED / NOT_RUN — owner-review intake. Public references: https://hexagonmath.org/2612.00486v1, https://hexagonmath.org/2612.00498v1, https://hexagonmath.org/2612.00439v1. Verify source, rights and exact scope; no external theorem claim admitted.

Generic public engineering only: review exact coefficient arithmetic, normalization, outward rounding and endpoint semantics, deterministic integer/rational operations and explicit resource exhaustion when a concrete language-level gap is demonstrated by admitted workloads. Preserve frozen core and RFC process; no mathematical theorem checker or private project scope. Require independent conformance examples for ambiguous normalization, interval endpoints, overflow and refusal.

Review actual interfaces, record ADOPT / MERGE / DEFER / REJECT with evidence, rationale and concrete prerequisites; preserve current priorities and compiler-first, owner, security and release gates. Only eligible authorized native work Pure MIND. Independently test/debug/verify before promotion. Documentation only; no expenditure, deployment, training or publication authorized.


## Scoped algebraic law and evaluation-order semantics (2026-12-05)

Status: PROPOSED / NOT_RUN — owner-review intake. Public research: https://arxiv.org/abs/2512.05421v3 (Aliaga-Rojas, Landero-Sepulveda, Inostroza-Ponta); verify exact revision, assumptions, rights and proof scope before reuse. No external theorem automatically admitted.

Generic public specification review. Assess existing numeric profiles and effect semantics for versioned operation-law contracts: identity, associativity (global or explicit guard), commutativity, distributivity by direction, inverse existence/uniqueness, cancellation and absorption. Separate mathematical law from representation-level law and exceptions (overflow, saturation, rounding, traps, NaN, signed zero where applicable). Nonassociative operations require declared parenthesization; law claims are not executable trust annotations. Define fail-closed behavior for unknown or unsupported contracts and preserve frozen core/RFC process. Conformance: independently checked positive laws, three distinct signs counterexample, two-sign restricted cases, noncommutative and saturating examples, effect/order mutations. Domain algebra remains library-owned.

Review actual HEAD and interfaces; record ADOPT / MERGE / DEFER / REJECT with rationale, evidence, concrete gap, owner and prerequisites. Existing compiler-first, scientific, rights, security, budget and release gates prevail. Eligible native implementation and tests Pure MIND, independent verification required. No training, spending, deployment or publication authorized. Documentation only.
