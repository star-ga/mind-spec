# Research roadmap

## Deferred research: numerical compatibility conformance (2026-11-29)

Status: Proposed; implementation and validation pending. Based on recent research (verify claims, revision and artifact rights before reproduction).

Owned work: conformance vectors for generic tensor and numeric primitives, after the compiler has them. One set of vectors, no second set. Core v1 stays frozen. A normative change goes through the RFC process.

Acceptance: pinned versions and fixtures, an independent reference, negative cases, and explicit unsupported and blocked cases. Strict-profile vectors have the same SHA-256 on CPU, GPU, TPU and NPU; a substrate with no run record is UNVERIFIED.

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

Status: Proposed; implementation and validation pending.

Owned work: capability and version compatibility, written as declarations in the existing capability and effect classes; the homes are spec/v1.0/mhs-future-profile.md and spec/v1.0/versioning.md. No canonical device representation, no device opcode and no format bump (RFC 0027 section 0.2 of the compiler repository), and no mandatory backend. Exact and approximate numeric profiles are distinct. A strict profile has a fixed reduction order or exact bounded accumulation. Guarded dimensions, masks and refusal of an unsupported operation are specified. Functional identity is separate from physical placement and telemetry. Core v1 stays frozen; a normative change goes through the RFC process.

Acceptance: pinned public or synthetic vectors for invalid shape, tail and all-masked cases, overflow, unsupported precision and version mismatch. Admitted targets are compared; strict-profile results have the same SHA-256 on CPU, GPU, TPU and NPU, and a substrate with no run record is UNVERIFIED.

**Conditional optimized-variant compatibility review (2026-12-20).** Nonnormative candidate vectors only after a numbered compiler gap and accepted RFC where required: pinned target/capability identity and numeric profile, legal shape guards and declared opcode/ABI/version, exact output or separately declared approximate tolerance, refusal for unknown capability, stale variant, invalid guard, unsupported precision or corrupted artifact. Selection measurements are observations, not canonical functional semantics; an immutable admitted variant can be replayed under its declared contract. No new device description, wire format, normative optimizer, core change or target parity claim before qualification.

## Ternary numerical conformance (2026-12-03)

Status: Proposed; implementation and validation pending.

Owned work: through the RFC process, the ternary encoding, widened accumulation, rounding, and exact versus approximate equivalence of the numeric profiles. Core v1 stays frozen.

A packed sign encoding (two values, +1 and -1, one bit each) with scale vectors is not a ternary encoding. It is a neighbour case of this section and enters through the same RFC process, only after the compiler kernel for it passes its gates. Its RFC then fixes the bit order, the word size, the byte order, the row or column order, the padding, the place and the order of each scaling step, the width of every stage (the two sums and the product of each scaling step) and the refusal states. A count of effective bits includes every stored byte. A lossless round trip of the stored form is a property of the serialization. It is no evidence about the distance to the uncompressed weights, and no evidence of equal results on CPU, GPU, TPU and NPU: those need a run record for each target. Acceptance of the intake of 2026-12-11, kept for this case: pinned rights-cleared sources, code/weight/data licences and IP review; frozen calibration/dev/held-out separation, independent reference and negative controls, matched quality/resource baselines, actual end-to-end memory, latency, energy and errors, retained negative results and explicit unsupported states. No weakening of acceptance or independent verification; no unqualified commercial claims. Pure MIND for new owned implementation/tests where supported; document prerequisites. Roadmap only; no implementation, training, spending, deployment or release change authorized.

Acceptance: vectors for invalid encoding, overflow, signed minima and grouping. Strict-profile results have the same SHA-256 on CPU, GPU, TPU and NPU; a substrate with no run record is UNVERIFIED.

## SHA-512 qualification and hash agility (2026-12-04)

Status: Proposed; implementation and validation pending. Core v1 stays frozen; a normative change goes through the RFC process.

- [ ] Specify, with the evidence chain of the compiler (RFC 0016 of the compiler repository), the full SHA-512 algorithm identifiers, the 64-byte digest encoding, domain separation and authenticated version transitions. SHA-384 and SHA-512/256 are distinct. No competing scheme identifier.
- [ ] Define cross-implementation conformance vectors for the existing SHA-256 profiles and the proposed SHA-512 profiles: unknown algorithm, width mismatch, ambiguous serialization, downgrade and mixed-version replay. The digest bytes are the same on CPU, GPU, TPU and NPU; a substrate with no run record is UNVERIFIED.
- [ ] A normative change waits for an independent cryptographic review and an interoperability test. No retroactive identity change and no protocol substitution.

### Algorithm and parameter identifiers (2026-12-05)

Status: Proposed; implementation and validation pending. Existing technical and release requirements remain in force. Default off.

Owned work: This entry extends the entry "SHA-512 qualification and hash agility (2026-12-04)". One RFC with conformance vectors for authenticated algorithm and parameter identifiers, digest widths, canonical preimages, key epochs, verification-policy versions and mixed-version renewal links. Core v1 stays frozen. The RFC defines the unknown, deprecated and refused profile outcomes.

Acceptance: Independent vectors for malformed serialization, downgrade, a missing signature leg and legacy readback. No implicit normative change.

## Conformance contract for constructed canonical IR (2026-12-05)

Status: Proposed; implementation and validation pending. Existing technical and release requirements remain in force. Default off.

Owned work: A versioned semantic contract for canonical IR that a generator constructs directly: types and shapes, effects, capabilities, budgets, proof obligations, operation and version identifiers. Static refinements are stated apart from runtime obligations. Core v1 stays frozen. A normative change goes through the existing RFC process. No second canonical encoding.

Acceptance: conformance vectors for malformed IR, unknown operations, rejected capabilities and budget overflow. Backward compatibility and false rejection are tested. Each strict exact vector gives the same SHA-256 on CPU, GPU, TPU and NPU; a substrate with no run record is UNVERIFIED.

## Non-owning callable reference semantics and conformance (2026-12-08)

Status: Proposed; implementation and validation pending; follows compiler roadmap "Borrowed callable references and bounded callback execution (2026-12-08)", GP-04 and RFC 0010. Frozen Core v1 remains unchanged; all normative additions require the existing RFC/versioning process. No implementation or support claim.

Owned work: The current deferred first-class-function text and E2037/E2600 are reconciled with Phase-1 direct closure desugaring (#267) before any normative edit; foreign FnPtr is distinct from a safe borrowed callable. Specify candidate exact typed signatures, initialization/non-nullness, non-owning context, explicit capture order and shared/exclusive mutable capability, synchronous parameter-only scope, non-escape and lifetime rules, branch/loop/call/module capability propagation, deterministic invocation/effect semantics and conservative refusal for unknown callees. Separate allocation-free reference formation from transitive no-heap/no-block/effect contracts and from target-specific ISR or WCET qualification. No implied generic closure ownership, async transfer, retained C callback, general lifetime inference or general function values. Syntax, diagnostic identifiers and representation remain RFC decisions. A two-word layout is a target-specific candidate, not a universal guarantee. Define direct specialization and typed indirect-call equivalence; canonical identities are symbolic and stable, never process addresses. Reuse existing region/capability and effect model and evidence carrier. Preserve existing MIC bytes for direct desugaring; any new operation, type or format change requires explicit compatibility and verifier/codec review. Specify fail-closed behavior on unsupported signatures, ABIs, effects, backends and malformed IR. C function-pointer+context interoperability is an explicitly scoped boundary; retained or asynchronous callbacks are a separate profile.

Acceptance: conformance vectors: positive named function, immutable and mutable captures, synchronous forwarding and ordered event accumulation; negative lifetime escape, alias conflict, signature mismatch, capability erasure, forbidden effects, foreign retention, unsupported target, malformed encoding. Independently check small formal lifetime/effect model; require evaluator/reference/self-host/native and MLIR conformance for actually supported lanes, stable same-target artifacts and exact output agreement on qualified CPU targets. Determinism scope: CPU targets only; GPU, TPU and NPU stay UNVERIFIED for callable references. Preserve previous rejection tests beyond admitted scope. No new normative text, private dependency, performance or safety claim until reviewed evidence and existing release gates pass.

## Borrowed callable aggregate ABI and inspection contracts (2026-12-08)

Status: Proposed; implementation and validation pending; addendum to non-owning callable reference semantics and the compiler inspection tooling roadmap (INS). Frozen Core v1 unchanged. No claim of implementation.

Owned work: Specify independently reviewable conformance vectors for shared borrowed aggregate arguments, stateful callable structs with mutable receiver, named free functions and explicit captured state under one synchronous signature; preserve nonescape and alias restrictions. Records have identity semantics; borrowed record arguments are read-only and non-escaping handles. Define target-qualified enum widths/discriminants, field offsets, size/alignment/padding, call-boundary classification and unsupported refusal; do not assume one layout across ISAs. The written number of a variant is defined by the specification ([Numbers of variants](spec/v1.0/language.md#numbers-of-variants)), and release 0.10.9 reads it in a cast; this item adds only the target-qualified width of an enum. The compiler does not yet honour `#[repr(C)]` size and nesting rules; no layout is labelled C-compatible until qualified. Distinguish typed language semantics from target ABI representation. Evaluate versioned structured inspection/manifest metadata with symbolic identities, pinned compiler/options/target and digest bindings, no runtime addresses or parallel MIC format.

Acceptance: Normative changes only via existing RFC process, with independent layout oracles and qualified compiler parity.

## Resource lifetime conformance (2026-12-10)

Status: Proposed; implementation and validation pending. Under the existing memory-model and callable conformance work, prepare candidate normative rules and positive/negative vectors for explicitly owned resources, transfers, borrows, region escape, alias invalidation, deterministic scope-exit cleanup order, partial initialization and early exits. Preserve existing shared record identity and slice capability semantics; no silent conversion of existing container bindings to moves. Distinguish static rejection, checked runtime failure, caller obligations at foreign boundaries and unsupported paths. Specify cancellation/unwinding only within independently admitted effect profiles. Alias-invalidation and region-escape vectors are written once and shared with the callable-reference conformance work. Frozen Core v1 remains unchanged until the applicable RFC is approved; no new syntax or safety guarantee asserted here.

## Sparse topology and field semantics (2026-12-09)

Status: Proposed; implementation and validation pending. Documentation-only proposal for later independent review; default off. Existing ownership, holds, release gates and priorities prevail. Reuse qualified components before adding interfaces; no implementation authorized.

Deferred conformance study: define candidate semantics for active coordinate sets, absent versus zero/background values, index-to-coordinate bijection, topology generations, duplicate handling, boundary and refinement rules, empty batches and checked overflow. Distinguish topology operations (exact) from floating-point field operators and differentiation. Extend existing vector registry only after compiler owner qualification; Core v1 stays frozen and normative changes require RFC.

Acceptance: pin exact source, numeric profile and inputs; use independent references and positive/negative controls; compare matched correctness, work, memory, end-to-end latency and failure/refusal behavior as applicable. Report actual measured substrates and scope, not projected parity or novelty; unrun targets UNVERIFIED.


## Statement and certificate contract review (2026-12-09)

Status: Proposed; implementation and validation pending. Deferred extension of existing mathematical verification and complexity research, not a new programme or proof admission. Existing roadmap-fit decisions, owner priority, release and verifier gates prevail.

- Nonnormative review of typed statement/certificate contracts: uniform versus per-input bounds, quantifier order, dependency and premise closure, machine model, bit complexity, real-number precision, oracle and nonuniform advice. Core v1 remains frozen; only demonstrated missing semantics may enter the existing RFC route.
- Acceptance: exact statement/domain and premise closure, independently checked reference and negative controls for missing boundary coverage, invalid quantifier exchange, nonfaithful encoding and hidden costs; report unsupported obligations and preserve failed attempts. An existence argument alone cannot give a computational bound without an explicit exhaustive construction faithful to the original budgets. Conditional theorem checking is not an unconditional proof of an open problem.
- New implementation/tests exclusively Pure MIND where supported; missing compiler capabilities are prerequisites. No implementation, proof promotion, release change, hardware access, spend or deployment authorized by this entry.

## Evidence-governed adaptive exploration (2026-12-09)

Status: Proposed; implementation and validation pending. Independent applicability review only, default off. Existing ownership, holds and release gates prevail. Based on recent research.

Review existing normative artifact/evidence profiles for typed claim dependencies and replay of recorded events. Core v1 remains frozen; only demonstrated semantic gaps enter the RFC route. No stochastic generation determinism claim.

Fixed-workflow comparisons (2026-12-12, from the intake "Research-workflow feedback dynamics and stability qualification"): the same profiles name the baseline identity, the resource unit, the experiment scope, the verifier identity, the uncertainty and the stop or refusal disposition of a fixed-workflow comparison. A record keeps activity, a measured outcome and an independently qualified result apart. No new envelope or policy authority; only a demonstrated gap enters the RFC route.

Session and execution interoperability (2026-12-12, deferred, from the intake "Session and execution interoperability qualification"): typed contracts for task identity, dispatch reconciliation, lifecycle states (an unknown outcome and a not-run state included), scoped capability, the lineage of sessions, usage units and independently qualified completion receipts are not language semantics today. The existing anchors are the stateful sessions of the compiler protocol RFC-0002 (MAP) and the idempotency and state-binding requirements of spec/v1.0/mhs-future-profile.md. Only a demonstrated semantic gap enters the RFC route, with vectors for duplicate and conflicting identity, unknown fields, schema compatibility, cancellation and stale authorization.

Research direction records (2026-12-14, deferred, from the intake "Exploration contraction mitigation and governed hypothesis search"): a nonnormative review of the typed identity of a research direction: its assumptions, its dependencies and lineage, its status (partial, refuted, open or verified), the scope of its independent checker, its budget and its stop reason. Semantic similarity is not equivalence, and novelty is not proof. The core stays frozen. Only a demonstrated semantic gap enters the RFC route, and no new schema comes without one.

Acceptance: compare against current implementation and matched-budget single/fixed/adaptive baselines as applicable, pin inputs and independent checkers, record duplicates, verified success, total compute/cost, failures, negative controls and interruption/replay. Distinguish novelty, evidence and proof. Unrun targets UNVERIFIED. New implementation/tests Pure MIND where supported; missing capabilities are prerequisites. No implementation, training, API spend, deployment, proof promotion or release change authorized.

## Governed external knowledge and freshness (2026-12-09)

Status: Proposed; implementation and validation pending. Independent applicability review only, default off. Existing ownership, priorities, holds and release gates prevail. Based on recent research.

Review existing normative evidence profiles for source identity, explicit unknown timestamps, version and snapshot references; Core v1 frozen, demonstrated gaps through RFC only.

Acceptance: frozen rights-cleared public scientific/software or synthetic fixtures only; pin source/version and independent oracle, compare matched baseline, test stale/missing/conflicting/revised records, duplicate lineage, access denial and interruption as applicable. Record negative results, provenance, freshness correctness and full cost. No surveillance, operational intelligence or physical action. Unrun UNVERIFIED. Pure MIND for new implementation/tests where supported; missing capabilities are prerequisites. No implementation, external API use, spend, training, deployment or release change authorized.

## Evidence-governed compositional retrieval (2026-12-09)

Status: Proposed; implementation and validation pending. Independent applicability review only, default off. Existing ownership, priorities, holds and release gates prevail. Based on recent research.

Review existing query/evidence contracts for typed semantics, explicit finite authorized scope, snapshot/ordering identity and partial/unknown coverage. Core v1 stays frozen; only demonstrated semantic gaps through existing RFC route.

Bounded-state context and recall (2026-12-13, deferred, from the intake "Bounded-state attention, governed recall and ultra-long context qualification"): typed contracts for a resident state budget, the total persisted state, the position domain, an approximation profile, source and version, integrity, authorization, expiry and deletion, an exact fallback and an UNKNOWN result are not language semantics today. Core v1 stays frozen. Only a demonstrated semantic gap enters the RFC route, with vectors for a stale record, a deleted record, a denied record and an approximate result labelled as exact.

Acceptance: frozen rights-cleared fixtures, pinned corpus/query/numeric profile and independent truth oracle; matched total compute/index/storage costs and quality curves, candidate/final recall, canonical ties, hard negatives, stale/missing/unauthorized records, false completeness and interruption as applicable. Separate representation limits from approximation and generalization; completeness only for independently checked authorized finite scopes, otherwise UNKNOWN. Negative/null results preserved; unrun UNVERIFIED. Pure MIND for new implementation/tests where supported; missing capabilities are prerequisites. No implementation, training, spend, deployment, proof promotion or release change authorized.


## Verified quantum program discovery — source qualification (2026-12-10)

Status: Proposed; implementation and validation pending. Deferred applicability review. Extend existing verification and optimization lanes, not a separate programme. Existing owner, roadmap-fit, release and verifier gates prevail.

- Nonnormative review of transformation contract identity: typed source/target semantics, alias/effect and ancilla obligations where applicable, exact versus approximate equivalence, declared error budget, cost model version, independent checker and refusal. Distinguish source-level theorem, logical quantum resource estimate, compiled target costs and measured execution. Core v1 frozen; any actual normative change follows existing RFC and conformance process.
- Based on recent research. Pin revisions, rights, specifications and assumptions before reuse. The reported savings are logical quantum resource estimates in specific models, not measured hardware speedups or classical complexity results.
- Acceptance: immutable statement and cost-model identity, independently checked semantics/error and cost, matched baselines, explicit construction and resource bounds, negative controls and failure retention. New owned implementations/tests Pure MIND where supported; identify compiler prerequisites. No implementation, native proof promotion, external execution, spending, deployment or release change authorized by this entry.


## Mathematical technique distillation — expert commentary intake (2026-12-11)

Status: Proposed; implementation and validation pending. Deferred source and applicability review under existing ownership, fit decisions, owner priorities, proof-policy and release gates. Extend existing research infrastructure rather than a new programme.

- Nonnormative review of reusable technique contracts: exact statement, typed domain, hypotheses, proof rule environment, source/dependency identity, applicability and explicit unsupported cases. Distinguish a technique suggestion from a certified instantiation; generalization requires an independent proof of the new statement. Core v1 remains frozen; only a demonstrated semantic gap enters existing RFC and conformance process.
- Based on recent research. Informal expert interpretation and editorial summaries are not independent theorem admission; pin underlying manuscripts, revisions, rights and exact claims before reproduction.
- Acceptance: exact statement and assumption scope, independent reference and negative controls for invalid generalization/transfer, source provenance, matched cost and explicit unresolved obligations. All eligible new owned implementation/tests Pure MIND; name missing prerequisites. No implementation, proof promotion, source/data transfer, research execution, spending, training, deployment or release change authorized by this entry.

## Proof-carrying computation under changed assumptions (2026-12-18)

Nonnormative conformance example for existing transformation contracts. Under exact equality on one declared integer type, a=b and b=c entail a=c. Without b=c, a=b=0 and c=1 refute the inference. Specify that a checked implication retains its premises. Include a separate tolerance case where 0 and 1, then 1 and 2, are within one unit but 0 and 2 are not. No language change.

Deferred review only. No implementation, proof promotion or release change authorized.

## Bit-sliced Boolean inference (2026-12-18)

Nonnormative example for packed Boolean semantics. For each bit lane select bit 4a+2b+c of an unsigned eight-bit table. Freeze lane order, valid tail mask and output order. Include asymmetric operand permutations, constant functions and XOR3. Require the same observable output across scalar and packed paths without prescribing target opcodes.

Deferred review only. No implementation, proof promotion or release change authorized.

## Authorization interface for behavioral configuration (2026-12-17)

Status: Proposed; implementation and validation pending. Core v1 stays frozen. A normative change goes through the existing RFC process. The policy project owns the authorization row of the registry and proposes the RFC.

Owned work: an RFC for the authorization row of the Core v1 registry, which is a stub. It states three rules. A content hash identifies bytes and is not authorization. A signature is authorship relative to pinned keys and is not authorization. Model output is a proposal and never an authority. It names the behavioral configuration classes and the refusal behavior that an implementation must show. It adds no normative text before the RFC is accepted.

Acceptance: conformance vectors for a configuration change with no authority, a valid content hash with no authority, a signature with no grant and a model-confidence request with no grant. Each is refused. Each strict exact vector gives the same SHA-256 on CPU, GPU, TPU and NPU, and a substrate with no run record is UNVERIFIED.

## Executable semantics of the canonical IR (2026-12-19)

Status: Proposed; implementation and validation pending. Core v1 stays frozen. A normative change goes through the existing RFC process. Based on recent research.

Owned work: a nonnormative review of `spec/v1.0/ir.md`, `shapes.md`, `memory.md` and `errors.md` for each rule that a machine-checked model needs and the text leaves open: evaluation order, trap results, integer edge cases, effects and the strict floating-point profile. A gap in an integer result, a conversion or the evaluation order is a cell of the entry "Integer, conversion and evaluation-order table (2026-12-01)". The rule identifiers are those of the entry "One rejection fixture for each rule (2026-12-01)". This entry adds no second table and no second rule inventory. Each other gap gets one accepting vector and one rejecting vector. A missing rule becomes one RFC. The compiler roadmap item GP-06 owns the machine-checked model and its reference evaluator. This repository holds no second model. The helper under `tools/core_ir` is not the reference evaluator.

Acceptance: one accepting vector and one rejecting vector for each listed gap. When the model and a vector disagree, the record names the defect; a vector is never changed to match. Each strict exact vector gives the same SHA-256 on CPU, GPU, TPU and NPU, and a substrate with no run record is UNVERIFIED. This entry authorizes no language change, no implementation and no proof promotion.

## Adaptive MIC/MAP serialization and compression qualification (2026-12-20)

Status: Proposed; implementation and validation pending. Deferred qualification within existing ownership and release gates; no new protocol or priority override.

Nonnormative review of existing MIC/MAP and canonical IR specifications: one canonical decoded artifact, versioned optional transport encoding, exact decoded size/limits, framing, compatible capability negotiation and deterministic refusal. If an actual contract gap is found, propose one RFC; frozen Core v1 and existing format version bytes remain unchanged. Specify algorithm/dictionary identity and bounded decode where applicable, no change to signature or hash inputs; preserve current exact and legacy compatibility profiles.

Acceptance: pinned cross-implementation round-trip and negative vectors for invalid IDs, unknown version/codec, truncated/oversized compressed input, dictionary mismatch, tampered payload, replay and unsupported capability. Compressed representations may vary without changing the canonical decoded bytes. Normative changes require RFC acceptance. No implementation, deployment, publication of performance claims or release change authorized by this entry. New owned code and tests in Pure MIND where supported; name missing compiler prerequisites.

## Causal recurrent feedback qualification (2026-12-20)

Status: Proposed; implementation and validation pending. Documentation only; no change to the current language, package surface, or release claims.

Extend generic numerical compatibility conformance only if an actual compiler gap is established: bounded causal iteration with explicit state dependencies, deterministic reductions and normalization zero/overflow/trap behavior, shape/mask rejection and strict versus approximate numerical profile. Independent frozen vectors for identity update and altered order/dependency; no new model-specific types, protocol or serialization, and no change to canonical artifact/hash semantics. Core v1 remains frozen; normative behavior only through the existing RFC/conformance process. Exact cross-target evidence only where executed; unrun substrates UNVERIFIED.


## Scope of computational resource contracts (2026-12-21)

P1 review proposal · BACKLOG / NOT_RUN. Existing priorities and approval gates remain in force.

Non-normative question for future RFC review, conditional on a demonstrated gap. Can existing contracts express the input size and encoding, cost unit, resource owner, initial knowledge, allowed preprocessing, error tolerance and worst-case or expected quantifier? Compare bounds only when these agree or a checked conversion is supplied.

Review two exact fixed-length one-way decoding examples with four possible symbols. One bit cannot distinguish all four without side information. It suffices if the receiver already has the high bit. A conformance proposal must distinguish those contracts and reject equality as evidence of a strict contradiction. No syntax or normative change proposed.


## Separate statement identity from proof replay outcomes (2026-12-29)

Status: Proposed; implementation and validation pending.

Priority P1. Existing priorities, holds and approval requirements remain in force.

Owned work: Non-normative review under existing certificate semantics. Determine whether a consumer can distinguish a source statement, its elaborated type, its allowed assumptions and the dependency closure actually checked. Specify which normalizations preserve identity before comparing results.

Acceptance: Use a harmless binder rename, a changed domain and an extra premise. Distinguish unsupported comparisons, exhausted budgets and invalid derivations. An incomplete check must never yield acceptance. Route only demonstrated gaps to the existing RFC process.


## Specify replay scope for stochastic training records (2026-12-29)

Status: Proposed; implementation and validation pending. Based on recent research.

Priority P1. Existing priorities, holds and approval requirements remain in force. This proposed extension requires independent evaluation.

Owned work: Non-normative review. Assess whether existing contracts distinguish logical draw identity, policy version, sample group, mask, truncation, reduction order, verifier error and update boundary. Keep a wrong answer distinct from a missing verdict.

Acceptance: Check that reordering independent workers preserves logical draws under a keyed profile. Change one draw key or checkpoint and require a distinguishable record. Define separately the conditions for matching outcomes, numerical tolerance and byte-identical replay. Route demonstrated gaps through the existing RFC process.

## Define the scope of proof transformation records (2026-12-29)

Status: Proposed; implementation and validation pending.

Priority P1. Existing priorities, holds and approval requirements remain in force.

Owned work: Extend the statement identity study with separate fields for the original target, source derivation, transformation, reconstructed derivation, checker and allowed assumptions. Distinguish byte compression, dependency pruning and a new proof of an equivalent statement.

Acceptance: Specify examples where compression round-trips exactly, an altered premise breaks target identity and a new axiom exceeds policy. Require explicit equivalence evidence for changed formulations. A smaller encoding alone grants no proof status. Follow the existing RFC process for normative changes.

## Specify partial replay coverage and resumption (2026-12-30)

Status: Proposed. Implementation and validation pending.\n\nPriority P1. Existing priorities, holds and approval requirements remain in force.\n\nOwned work: Extend proof transformation records with a frozen target set, coverage and per-target outcomes. Define when interrupted records may be combined. Bind resumption to input identity, checker semantics and trust policy. Record operational changes separately.\n\nAcceptance: For two targets, specify partial completion, duplicate coverage, conflicting verdicts and retry under a higher memory limit. A duplicate cannot fill a missing target. Preserve disagreement for review and treat exhausted resources as inconclusive. Route normative proposals through the existing RFC process.

## Allocation replay and failure contracts (2027-01-01)

P0 proposal · BACKLOG / NOT_RUN. Document current arena and reusable allocator behavior separately before proposing changes through the RFC process. Cover alignment, zero and negative sizes, arithmetic overflow, exhaustion, reset, and resize. Record when a refusal preserves the original allocation and when the specified behavior terminates the process.

For identical policies, layouts and ordered requests compare logical IDs, offsets and outcomes. Across different layouts compare only specified observable behavior. Exclude raw addresses and timing from semantic equality. Require examples for failed growth, incomplete traces and divergent worker schedules. New executable examples use pure MIND. No ABI change.

## Define when finite domain coverage is complete (2027-01-01)

Proposed review only. NOT_RUN. Existing priorities, holds and approval requirements remain in force.

Review an optional MIC/MAP coverage contract. Specify a frozen domain, endpoint conventions, partition mapping, multiplicities, checked arithmetic, witness semantics and a distinct inconclusive outcome for interruption. Require exact disjoint union or a checked symmetry argument. Include a gap hidden by a duplicate, a wrong orbit weight, a surviving cell and a complete but redundant cover. Distinguish inclusion-minimal from minimum over a stated candidate family. Keep normative changes behind the existing RFC process.

## Specify overflow and partial results for bounded enumeration (2027-01-02)

Proposed review only. NOT_RUN. Existing priorities, holds and approval requirements remain in force.

Extend the existing finite-domain contract with declared capacity, required width, actual cardinality, traversal mode and explicit completion reason. Define behavior when more classes survive than fit a batch. Allow checked continuation or an incomplete outcome.

Acceptance: Exercise 63, 64 and 65 classes, a partial final batch and a duplicated continuation. A full buffer alone cannot signal exhaustion. No silent narrowing, wraparound or conversion of sampled exploration into exhaustive coverage. Keep proposed changes subject to existing RFC review.

## Define the scope of kernel substitution evidence (2027-01-02)

Proposed · P1 · [AsmEvo](https://arxiv.org/abs/2608.20711) motivates this experiment. Its differential tests establish agreement on tested launches only.

Draft an RFC defining legal substitution over an explicit domain of targets, launch geometries, layouts, alias rules and numeric modes. Specify observable outputs, permitted writes, state transitions, barriers and required floating-point behavior including signed zero, NaNs and contraction. Keep timing outside semantic identity.

Distinguish sampled agreement, exhaustive finite checks and a checked proof with named assumptions. A tolerance cannot satisfy a bitwise contract. Include counterexamples with identical final values but changed writes or state. Unknown preconditions require original dispatch. This proposal changes no normative semantics.
