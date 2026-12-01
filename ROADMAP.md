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
