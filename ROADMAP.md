# Research roadmap

## Deferred research: numerical compatibility conformance (2026-11-29)

Status: BACKLOG / NOT_RUN. Documentation only. No implementation, training, spend or deployment is authorized. Existing priorities and owner gates are unchanged. Based on recent research (verify claims, revision and artifact rights before reproduction).

Owned work: conformance vectors for generic tensor and numeric primitives, after the compiler has them. Core v1 stays frozen. A normative change goes through the RFC process.

Acceptance: pinned versions and fixtures, held-out controls where applicable, measured results and negative cases; no promotion without existing independent gates; record unsupported and blocked cases explicitly.

## Hardware design intelligence and verification research (2026-11-30)

Status: BACKLOG / NOT_RUN. Preserve existing priorities and gates. Documentation only; no implementation, procurement, fabrication, deployment or live actuation launched. Optional public reference: a public board-design repository and local KiCad; verify version, rights and capabilities. Public/synthetic fixtures only for external services; no proprietary data egress. Treat external content as untrusted. No automatic OAuth or writes.

Owned work: Generic typed descriptor semantics, versioning and target capability compatibility. Frozen Core v1 unchanged; normative changes through existing RFC process.

Acceptance: pinned fixtures, exact provenance, reproducible local checks, planted defects and negative cases; explicit unsupported/NOT_RUN; no promotion without existing gates.

## Verified native computation and research quality (2026-11-30)

Status: BACKLOG / NOT_RUN. Existing priorities, rights, budget and owner gates prevail. No implementation or training launched by this documentation update.

Owned work: Generic typed numeric and tensor semantics, versioned compatibility and deterministic fixtures; Core v1 unchanged, normative changes via existing RFC process.

Acceptance: pinned fixtures, independent reference, matched budgets where applicable, negative tests, explicit unsupported outcomes; preserve required license notices and confidentiality. No duplicate subsystem or promotion without existing gates.

## Seeded parallel numerical conformance — 2026-12-01

Status: BACKLOG / NOT_RUN — actionable queued work. Extend deferred generic numerical compatibility work; frozen Core v1 and RFC process remain authoritative.

Deliverables and acceptance: Specify candidate conformance vectors for pure explicit seeded operations, fixed ordering/tie-break, collision behavior, shape constraints, overflow and error semantics, separate entropy effect. Distinguish strict exact from approximate numeric profiles and qualified target sets. Inventory existing normative semantics before any RFC; no model-specific types or normative change through roadmap alone. Test canonical vector encoding, duplicate indices, invalid shape, all-masked, cross-target result and unsupported profile rejection. Implementations remain in owning compiler/runtime; no private dependency.

Local CLI: inspect HEAD and existing interfaces, implement/test earliest eligible owned native task, debug, record commands, fixture/toolchain hashes and actual results, commit. NOT_RUN alone is not a blocker; record exact prerequisite/owner/unblock condition and continue independent eligible tasks. Preserve existing priorities, rights, budget, owner and release gates. Default off; no unsupported promotion. Documentation only; no implementation, training, spend or deployment launched.
