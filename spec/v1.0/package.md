# Package Management Specification

This document specifies the package management system for MIND, including dependency resolution, registry protocol, lockfile format, and supply chain security features.

## Overview

> **State.** The open reference compiler `mindc` 0.10.9 resolves the dependencies that
> [this section](#dependencies-as-mindc-resolves-them-0109) names, and it has the commands `mindc lock` and `mindc fetch`. It has no command
> that installs, adds, publishes or audits a package. The state of the other parts is under
> [Reference Implementation Status](#reference-implementation-status-mind-runtime).

This specification of the MIND package manager covers:

- **PubGrub CDCL Resolver**: Modern satisfiability-based dependency resolution
- **Content-Addressed Storage**: SHA-256 based deduplication and integrity verification
- **Lockfile Format**: Deterministic, reproducible builds with cryptographic hashes
- **Sparse Registry Protocol**: HTTP-based package index with efficient caching
- **Supply Chain Security**: SLSA provenance, SBOM generation, and vulnerability audit

## Manifest Format (Mind.toml)

The manifest of a project is the file `Mind.toml` in the root folder of the project.

```toml
[package]
name = "my-package"
version = "1.0.0"
edition = "2026"
license = "MIT"
description = "Package description"
repository = "https://github.com/org/repo"
authors = ["Author Name <email@example.com>"]
keywords = ["keyword1", "keyword2"]

[build]
entry = "src/main.mind"

[exports]
c_abi = ["infer"]

[dependencies]
core = "1.0"
tensor = { version = "2.0", features = ["gpu"] }
my-lib = { git = "https://github.com/org/my-lib", branch = "main" }
local-lib = { path = "../local-lib" }

[dev-dependencies]
test-utils = "1.0"

[features]
default = ["std"]
std = []
gpu = ["tensor/gpu"]

[workspace]
members = ["packages/*"]

[workspace.dependencies]
shared-dep = "1.0"
```

### Project layout

- **Source root and entry.** The source root is the folder `src`, and the entry file is `src/main.mind`. The key
  `[build] entry` can name another entry file, by its path from the root folder of the project; the source root is then
  the folder of that file.
- **Modules.** One file is one module. The name of the module is the path of the file from the source root, with `.`
  between the segments and without `.mind`, and `import a.b;` names the module of the file `src/a/b.mind`;
  `import crate.a.b;` names the same module. The name is the same with and without a list `sources` in a table
  `[targets.<name>]`. `std` at the head of an import always names the standard library, so the file `src/std/vec.mind`
  is the module `crate.std.vec`, and `crate` there always names the source root, so the file `src/crate/a.mind` is the
  module `crate.crate.a`.
- **Exports.** `[exports] c_abi` is a list of names of `pub` functions, as in `c_abi = ["infer"]`. An entry that is
  not a C-style identifier, or that names no `pub` function of the project, is refused with
  [`E6010`](./errors.md#e6010-invalid-manifest-export).

- **Tool attributes.** `[attributes] tools` is the list of the first segments that a tool attribute
  ([Attributes](./language.md#attributes)) can have: with `tools = ["fmt"]` the attribute `#[fmt.skip]` is valid. The
  list is empty when the key is missing.

## Lockfile Format (mind.lock)

```toml
[metadata]
version = "1"
generated = "2026-01-20T21:45:00Z"
root = "my-package"

[metadata.checksums]
"my-package 1.0.0" = "sha256-abc123..."

[[package]]
name = "core"
version = "1.0.0"
source = "registry+https://packages.mindlang.dev"
integrity = "sha256-a1b2c3d4e5f6..."
dependencies = []

[[package]]
name = "tensor"
version = "2.0.0"
source = "registry+https://packages.mindlang.dev"
integrity = "sha256-b2c3d4e5f6a1..."
features = ["gpu"]
dependencies = ["core 1.0"]
```

## Dependencies as `mindc` resolves them (0.10.9)

`mindc` resolves `path` and `git` dependencies. It has no registry client. The registry
source, the index protocol and the `[[package]]` form above are the design of a later
client.

`mindc lock` writes `Mind.lock` with `schema_version = 1` and one `[[dependencies]]` entry
for each dependency:

| Field | Meaning |
|-------|---------|
| `name` | Key of the dependency in `Mind.toml` |
| `source` | `path:<path>` or `git+<url>` |
| `rev` | Full 40-character commit of a git dependency; empty for a path dependency |
| `requested` | The `tag` or the `branch` that `Mind.toml` names, as `tag:v1` or `branch:main`; written since v0.10.9, and only for a git dependency that names one of the two |
| `tree_sha256` | Hash of the file tree |
| `source_resolved` | Path on this machine |

A git dependency can name `rev`, `tag` or `branch` in `Mind.toml`. The lock records the
commit, and a later fetch takes that commit, not the branch. A symbolic link in a fetched
tree is refused.

`tree_sha256` is SHA-256 of the concatenation, over the files in ascending order of their
relative path with `/` separators, of: path, `0x00`, lowercase hex SHA-256 of the file,
`0x00`. `.git` and `.mind_tree_sha256` are left out. A build refuses a missing lock and a
tree whose hash differs from the lock.

The value protects the files against a change after `mindc lock`. It does not show who
wrote them: review the commit that the lock names.

## Integrity Hash Format

Package integrity uses the Subresource Integrity (SRI) format:

```
<algorithm>-<base64-encoded-hash>
```

Supported algorithms:
- `sha256` (required)
- `sha384` (optional)
- `sha512` (optional)

## Dependency Resolution

### PubGrub Algorithm

The resolver uses the PubGrub algorithm with Conflict-Driven Clause Learning (CDCL):

1. **Unit Propagation**: Derive forced package versions from constraints
2. **Decision**: Select an unresolved package and try a version
3. **Conflict Analysis**: On conflict, derive a learned clause
4. **Backjump**: Return to the earliest decision that caused the conflict

### Version Selection Strategies

| Strategy | Description |
|----------|-------------|
| `minimal` | Select lowest satisfying version |
| `maximal` | Select highest satisfying version |
| `hybrid` | Maximal for direct deps, minimal for transitive |

### Multi-Version Isolation

When diamond dependencies require different versions:

| Mode | Behavior |
|------|----------|
| `unified` | Error on version conflict |
| `isolated` | Allow multiple versions with namespace isolation |
| `hybrid` | Isolate only when necessary |

## Sparse Registry Protocol

### Index URL Structure

```
https://packages.mindlang.dev/index/
├── 1/                    # 1-char names
│   └── a                 # package "a"
├── 2/                    # 2-char names
│   └── ab                # package "ab"
├── 3/                    # 3-char names
│   └── a/
│       └── abc           # package "abc"
└── ab/                   # 4+ char names
    └── cd/
        └── abcdef        # package "abcdef"
```

### Index Entry Format

```json
{
  "name": "tensor",
  "vers": "2.0.0",
  "deps": [
    {"name": "core", "req": "^1.0", "features": [], "optional": false}
  ],
  "cksum": "sha256-b2c3d4e5f6a1...",
  "features": {"gpu": ["cuda-backend"]},
  "yanked": false
}
```

### HTTP Headers

| Header | Purpose |
|--------|---------|
| `ETag` | Cache validation |
| `If-None-Match` | Conditional request |
| `If-Modified-Since` | Conditional by date |
| `Authorization` | Bearer token for private registries |

## Supply Chain Security

### SLSA Provenance

Attestations follow the in-toto SLSA format:

```json
{
  "_type": "https://in-toto.io/Statement/v1",
  "subject": [{
    "name": "tensor-2.0.0.crate",
    "digest": {"sha256": "b2c3d4e5f6a1..."}
  }],
  "predicateType": "https://slsa.dev/provenance/v1",
  "predicate": {
    "buildDefinition": {
      "buildType": "https://mindlang.dev/build/v1",
      "externalParameters": {...},
      "internalParameters": {...}
    },
    "runDetails": {
      "builder": {"id": "https://mindlang.dev/builders/example"},
      "metadata": {"invocationId": "..."}
    }
  }
}
```

### SLSA Levels

| Level | Requirements |
|-------|-------------|
| Level 1 | Documentation of build process |
| Level 2 | Hosted build service, signed provenance |
| Level 3 | Hardened builds, non-falsifiable provenance |

This chapter defines no check by which a client verifies the identity of a builder.
Client verification of SLSA provenance is not specified in 1.x.

### SBOM Formats

#### SPDX 3.0

```json
{
  "spdxVersion": "SPDX-3.0",
  "documentNamespace": "https://mindlang.dev/sbom/...",
  "packages": [{
    "SPDXID": "SPDXRef-Package-tensor-2.0.0",
    "name": "tensor",
    "versionInfo": "2.0.0",
    "downloadLocation": "https://packages.mindlang.dev/...",
    "checksums": [{"algorithm": "SHA256", "checksumValue": "..."}]
  }],
  "relationships": [...]
}
```

#### CycloneDX 1.5

```json
{
  "bomFormat": "CycloneDX",
  "specVersion": "1.5",
  "components": [{
    "type": "library",
    "name": "tensor",
    "version": "2.0.0",
    "purl": "pkg:mind/tensor@2.0.0",
    "hashes": [{"alg": "SHA-256", "content": "..."}]
  }],
  "dependencies": [...]
}
```

### Vulnerability Audit

Integration with Open Source Vulnerabilities (OSV) database:

```
GET https://api.osv.dev/v1/query
POST body: {
  "package": {"name": "tensor", "ecosystem": "Mind"},
  "version": "2.0.0"
}
```

## Policy Enforcement

### Policy Levels

| Level | Vulnerabilities | Licenses | Integrity |
|-------|----------------|----------|-----------|
| `permissive` | Warn critical | Allow all | Warn missing |
| `standard` | Block critical/high | Deny copyleft | Require all |
| `strict` | Block all known | Allow-list only | Require + verify |

"Verify" for a registry package is not specified in 1.x. A `cksum` from the registry that
also serves the file shows damage in transfer, not a change by a party that controls the
registry.

### License Categories

| Category | Examples |
|----------|----------|
| Permissive | MIT, Apache-2.0, BSD-3-Clause |
| Weak Copyleft | LGPL-2.1, MPL-2.0 |
| Strong Copyleft | GPL-3.0, AGPL-3.0 |
| Proprietary | Custom, Commercial |

## Workspace Support

### Member Discovery

Glob patterns supported:
- `packages/*` - All immediate children
- `packages/**` - Recursive
- `crates/mind-*` - Pattern matching

### Dependency Inheritance

```toml
# Root Mind.toml
[workspace.dependencies]
core = "1.0"

# Member Mind.toml
[dependencies]
core.workspace = true  # Inherits version from workspace
```

## Error Codes

| Code | Description |
|------|-------------|
| P1001 | Package not found in registry |
| P1002 | Version not found |
| P2001 | Dependency resolution conflict |
| P2002 | Cycle detected in dependencies |
| P3001 | Integrity verification failed |
| P3002 | Signature verification failed (reserved: package signatures, keys and trust roots are not specified in 1.x; release signing is in [`security.md`](./security.md#cryptographic-integrity)) |
| P4001 | Policy violation (vulnerability) |
| P4002 | Policy violation (license) |

## Conformance

Implementations MUST:

1. Support the manifest format specified above
2. Generate lockfiles with integrity hashes
3. Verify integrity on install, against the value that the project's lock file records
4. Support the sparse registry protocol
5. Implement PubGrub or equivalent resolver

Implementations SHOULD:

1. Support SLSA provenance generation and verification
2. Support SBOM generation in SPDX or CycloneDX format
3. Integrate with OSV for vulnerability scanning
4. Support policy enforcement

## Reference Implementation Status (`mind-runtime`)

> **Scope note (2026-09-12):** the module table below describes the private
> `mind-runtime` implementation and is not publicly verifiable from the open
> `star-ga/mind` repository, which today ships `src/package/manifest.rs` only.
> Treat these rows as an implementation status report, not as an open-source
> conformance claim.

The reference package manager in `mind-runtime` reports the following implementation status for the normative package-management requirements and production features:

### Implemented Modules

| Module | Status | Description |
|--------|--------|-------------|
| `manifest.rs` | ✅ Complete | TOML parsing with serde, workspace inheritance |
| `lockfile.rs` | ✅ Complete | Deterministic generation, integrity verification |
| `resolver.rs` | ✅ Complete | PubGrub CDCL with all three strategies |
| `registry.rs` | ✅ Complete | Sparse protocol, async HTTP with reqwest |
| `workspace.rs` | ✅ Complete | Glob patterns, dependency inheritance |
| `audit.rs` | ✅ Complete | OSV integration, severity filtering |
| `sbom.rs` | ✅ Complete | SPDX 3.0 and CycloneDX 1.5 generation |
| `provenance.rs` | ⚠️ Legacy profile | SLSA Level 1-3 metadata and Ed25519 signing/verification are present in the private implementation; the required ML-DSA-87 + SLH-DSA-SHAKE-256s hybrid profile remains pending implementation and release evidence (see [`security.md`](security.md)) |

### Production Dependencies

The reference implementation uses the following production-grade crates:

- `reqwest` — Async HTTP client for registry operations
- `tokio` — Async runtime for concurrent fetches
- `ed25519-dalek` — Legacy dependency used by the current private provenance implementation
- `sha2` — SHA-256/384/512 integrity hashing
- `serde` / `toml` — Manifest and lockfile serialization
- `semver` — Semantic version parsing and comparison
- `uuid` / `chrono` — Unique identifiers and timestamps

### Multi-Version Isolation

The resolver supports all three isolation modes:

- **Unified**: Errors on any version conflict (strictest)
- **Isolated**: Namespace isolation for diamond dependencies
- **Hybrid**: Isolates only when necessary (default)

### Security Features

- **Vulnerability Scanning**: OSV database queries with configurable severity thresholds
- **License Compliance**: SPDX expression parsing, category-based policy gates
- **Provenance Verification**: Ed25519 verification is present in the current private implementation; the required ML-DSA-87 + SLH-DSA-SHAKE-256s hybrid verification and Sigstore compatibility remain pending implementation and release evidence
- **Integrity Checking**: SRI-format hashes verified on every install

### Target Platforms

The package manager is tested on:

- Linux (x86_64, aarch64)
- macOS (x86_64, Apple Silicon)
- Windows (x86_64)

## References

- [PubGrub Algorithm](https://nex3.medium.com/pubgrub-2fb6470504f)
- [SLSA Framework](https://slsa.dev/)
- [SPDX Specification](https://spdx.dev/)
- [CycloneDX Specification](https://cyclonedx.org/)
- [OSV Schema](https://ossf.github.io/osv-schema/)
