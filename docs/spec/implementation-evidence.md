<!--
MIND Language Specification — Community Edition

Copyright 2025 STARGA Inc.
Licensed under the Apache License, Version 2.0.
-->

# Implementation evidence

This page records how a public implementation claim can be checked. A source
reference establishes a contract or code path; it does not establish that a
particular binary was built, that a feature was enabled, or that a benchmark
was reproduced. Those facts require a receipt with the fields below.

## Reference under review

> **Release status (2026-12-31).** The reference below was observed on 2026-10-07 and is a dated receipt.
> Commit `7831998b` and every compiler commit that this page cites as past `v0.10.2` are part of the
> `v0.10.3` tag (2026-11-18). The rows below say that the default backend is `mlir`: that was true at
> `7831998b`. Since `v0.10.3` the default backend of `mindc build` is `native`. The current reference
> compiler is `v0.10.9` (2026-12-31). This page has no
> receipt for `v0.10.4`, `v0.10.6`, `v0.10.8` or `v0.10.9`: the native backend items of `v0.10.4` are recorded in
> [MLIR Lowering](../../spec/v1.0/mlir-lowering.md#native-backend-refusals-informative).

The source reference used for the current compiler observations is
[`star-ga/mind@7831998b07a23d3c973d56505aa761a696ea8df9`](https://github.com/star-ga/mind/tree/7831998b07a23d3c973d56505aa761a696ea8df9),
observed 2026-10-07 (`main`, commit date 2026-10-07; previous accepted source `c8efcf9a`). Unlike that previous step, compiler sources differ between the two references. The reference is 580 commits past the `v0.10.2` tag. The compiler commits cited in the gate rows below for the native bridge and its fence (`52bd6d3b`, `ccbb00b8`, `a1b0b5f5`, `f6541e21`), the `stage1.elf` rebuild (`593abbc7`), the formatter and `mindc check` (`eb872eaf`, `f2fc890d`, `6f9ac5eb`, `fbb08821`), the MLIR `!=` predicate (`2597ee9c`) and the MLIR toolchain messages (`3f9b80df`) are on `main` after that tag, so none of them is part of the released `v0.10.2` artifact. The `v0.10.2` release refuses `--backend native` with `error[backend]` and exit status 2. No release artifact digest, host/target substrate, or
command receipt is attached to this source-only review; those fields remain
**UNKNOWN** until recorded with the artifact.

| Field | Value |
| --- | --- |
| Source SHA | `7831998b07a23d3c973d56505aa761a696ea8df9` |
| Features | **UNKNOWN** for an installed binary. The documented full working build uses `mlir-build std-surface cross-module-imports`; see [`docs/cli.md`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/docs/cli.md#L39-L58). |
| Artifact SHA / filename | **UNKNOWN** |
| Command, host/target substrate, timestamp | **UNKNOWN** |

## Release requirements and scoped contract checks

Keep release requirements, comparative claims, and migration inventory in one
report with separate verdicts. A performance result cannot compensate for a failed
mandatory release requirement. The examples below describe scoped contracts, not
an exhaustive release checklist. A source-verified row does not establish that an
artifact passed the check.

| Gate | Public source contract | Source status | Receipt status and boundary |
| --- | --- | --- | --- |
| Native executable target | `--backend native` is a separate build path; the native bridge accepts `binary` emission and rejects library/object emission (exit status 2) because the frozen backend emits static ET_EXEC. [`src/bin/mindc.rs`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/bin/mindc.rs#L87-L96) declares the argument (default `mlir` at that reference) and [dispatches it](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/bin/mindc.rs#L899-L910); [`src/build/native_bridge.rs`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/build/native_bridge.rs#L62-L80) enforces the emission boundary. Before the frozen compiler runs, the bridge applies a [first fence](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/build/native_bridge.rs#L273-L294): a source scan, then an IR predicate. The IR predicate ([`admit_binop`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/ir/frozen_profile.rs#L176-L189)) admits `+ - *`, the six comparisons and, with `std-surface`, the bitwise `&`, `\|` and `^` by operator alone. It does not see operand types, so it admits the same operators on integer operands, including the unsigned ordered comparisons listed as open below. The native emitter lowers the `f64` comparisons IEEE-ordered ([`main.mind`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/examples/mindc_mind/main.mind#L44646-L44690)): `<`, `<=`, `>`, `>=` and `==` are false and `!=` is true when an operand is NaN, as with the MLIR path’s `arith.cmpf` predicates `olt`, `ole`, `ogt`, `oge`, `oeq` and `une` ([`src/mlir/lowering.rs`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/mlir/lowering.rs#L11903-L11915); `une` for `!=` since `2597ee9c`, while the `v0.10.2` release lowered `!=` as `one`); the gate named in the next cell compares the two builds on a 14-pair truth table (`ccbb00b8`). The source scan ([`profile_frozen_admits_source`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/ir/frozen_profile.rs#L56-L64)) refuses a scalar `f32`, `F32`, `f16`, `F16`, `bf16` or `BF16` in any type annotation in the user source (std modules are not scanned) as `type.non_f64_float`: `let` and `const` annotations, parameters, return types, struct fields, nested element types such as `[f32; 4]`, `as f32` casts and the call form `f32(x)` (`a1b0b5f5`; compiled in every feature set since `f6541e21`; the native bridge itself runs only in builds with `std-surface`, a default feature, and without it `--backend native` refuses with `backend.native_unavailable`, exit status 3). Tensor element dtypes are not counted. Tensor constants and operations are refused by the IR predicate under their own names (`const-tensor`, `tensor.*`). A tensor type that appears only in a signature has no such IR construct, and this page did not check which fence refuses it. The predicate still refuses `/`, `%`, `<<`, `>>`, array stores and tensor operations by name (`binop.div`, `binop.mod`, `binop.shl`, `binop.shr`, `aggregate.array_store`, `tensor.matmul`, ...). It also refuses any call to a function the program does not define (`call.undefined_or_builtin`). That covers the intrinsics behind casts such as `as i64` and struct returns, and calls into the standard library. In the bridge, closure admission runs after lowering and before both halves of the first fence. So such a call in a function reachable from the entry, from an export or from a call at module top level is refused first as `closure.unresolved_edge`, naming the callee, and `call.undefined_or_builtin` is the label for the same call in a body that none of those roots reaches. A call to an undefined name written directly at module top level is refused as `closure.missing_entry_root`. For the same reason, an `as f32` cast or `f32(x)` in a reachable body, which lowers to a call to `__mind_conv_f32`, is refused as `closure.unresolved_edge` before the source scan can report `type.non_f64_float`. A refusal is `error[backend-native]` with exit status 3 and no fallback to the MLIR path. | Verified from source. The bridge’s final output fence checks ELF magic and minimum length; an independent ET_EXEC header receipt is still required for a binary release claim. The first-fence behaviour is read from `src/ir/frozen_profile.rs`, `src/eval/narrow_scan.rs` and the unit tests in `frozen_profile.rs` (`comparison_in_a_float_module_is_admitted`, `div_in_a_float_module_is_still_rejected`, `every_non_f64_float_spelling_is_rejected`); the earlier module-wide refusal `binop.compare_in_float_module` is gone. The order of lowering, closure admission and the two halves of the fence is read from `admit_merged_program` in `src/build/native_bridge.rs` and from `src/ir/native_closure.rs`; the lowering of `as f32` and `f32(x)` to `__mind_conv_f32` is read from `src/parser/mod.rs` and `src/eval/lower.rs`. `tests/native_closure_admission.rs` calls the closure functions directly, and no test was found that runs an `f32` program through the bridge. The IEEE-ordered lowering is read from `main.mind` and from [`ri_d1_frozen_profile_gate.py`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/examples/mindc_mind/ri_d1_frozen_profile_gate.py#L95-L126), which builds 14 operand pairs (NaN on either or both sides, NaN against infinity, signed zeros, finite pairs) and requires each to match the MLIR build and an IEEE-754 oracle computed in Python. That gate was not run for this page. The bridge runs the committed `examples/mindc_mind/testdata/selfhost_loop/stage1.elf` (or the file named by `MINDC_NATIVE_ELF`), not `main.mind`; `ccbb00b8` reseeded `stage1.elf` and `593abbc7` rebuilt it. This page did not check that binary against the source. Admission by the first fence does not mean a program builds: the frozen compiler applies its own refusals afterwards. | Artifact and command receipt **UNKNOWN**. At that reference the opt-in boundary is `mindc build --backend native --emit binary`; library emission belongs to the MLIR path. The float evidence covers `f64` only and x86-64 Linux static ELF only: the compiler’s audit ([`docs/independence-audit-plan-20260925.md`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/docs/independence-audit-plan-20260925.md#L41-L46), section 2) lists the native target as x86-64 Linux static ELF only, records that `--backend native --target <other>` still emits x86-64 Linux and exits 0, and says the native emitter has not run on ARM. At this reference the bridge is called without the `--target`, `--release` or `--optimize` values ([`src/bin/mindc.rs`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/bin/mindc.rs#L899-L910)), so they have no effect on a native build. Record the substrate from the artifact, not from the command line. The RI-D1 gate runs in preflight, not in CI, and exited 1 at that audit’s measurement (3 of 5 in-profile programs failing), so no passing gate run is attached and the comparison receipt is **UNKNOWN**. The compiler’s [matrix row 10](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/docs/RI_DEPENDENCY_MATRIX.md#L182-L202) leaves open unsigned 64-bit ordered comparison and the float-to-integer conversion of NaN or out-of-range values in a float-returning `main` (inferred from source, unproven). This row is not a claim of IEEE-754 conformance for native float arithmetic. |
| Cross-module imports | `cross-module-imports` is an optional feature and depends on `std-surface`; it is not a blanket assertion that the resolver is absent. [`Cargo.toml`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/Cargo.toml#L357-L398) and the resolver’s feature gates define this boundary. | Verified from source. | A project-resolution receipt using a compiler built with Cargo feature `cross-module-imports` is **UNKNOWN**. A default/no-feature build cannot be used as evidence for the opt-in path. |
| CLI capability metadata | `mindc --version` prints the package version and only the components compiled under the enabled feature gates; `mindc --stability` prints the public stability model. [`src/bin/mindc.rs`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/bin/mindc.rs#L1438-L1468) | Verified from source. | The output is partial capability metadata, not binary/source identity. Artifact SHA and feature manifest remain **UNKNOWN** until captured. |
| Formatter write guard and check drift | `mindc fmt` (also with `--check` or `--stdin`) refuses to write when its output has fewer occurrences of any identifier-shaped word than its input: it prints an `error[fmt]` message, exits 1 and leaves the file unchanged (with `--stdin`, it writes nothing to stdout) ([`format_source`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/fmt/mod.rs#L90-L98) and [`lost_identifiers`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/fmt/mod.rs#L118-L145); `eb872eaf`). Comments, string literals and numeric literals are excluded from the count, and each `import` in the output is credited against one `use` in the input. The parser keeps the spellings its desugars used to drop (`true` and `false`, `module` headers and their attributes, `q.` module qualifiers, `export` categories, and the `as Y` alias of `use X as Y` and `import X as Y`; the printer writes `use` as `import`), so the printer writes them back (`f2fc890d`). `mindc check` formats with the same standalone parse ([`parse_for_format`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/parser/trivia.rs#L309-L320), no cross-module resolution) and reports `fmt::drift` as an error ([`check_fmt`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/check/fmt_pass.rs#L17-L67)), or `fmt::unformattable` as a warning at line 1, column 1 when the formatter refuses the file; the exit status stays 0 when no error is reported (`6f9ac5eb`). | Verified from source in `src/fmt/mod.rs`, `src/fmt/cli.rs` and `src/check/fmt_pass.rs`. Tests: `tests/check_fmt_drift_reported.rs` (a badly laid-out file with an imported type fails `check`; a file the formatter refuses is reported), `tests/fmt_surface_spelling_roundtrip.rs` and `tests/fmt_bool_literal_roundtrip.rs` (the kept spellings). No test names `LossyFormat` or pins the text of the `mindc fmt` refusal. | Receipt **UNKNOWN**: no `mindc fmt` or `mindc check` run on an artifact is attached. Limits: the guard is one-directional and counts words, so it cannot see reordering, changed literals or added identifiers. `true` and `false` used as match patterns still print as `1` and `0`, so a file that uses them is unformattable (reported as `fmt::unformattable`) rather than formatted. |
| Check reporters | `mindc check --reporter json` and `--reporter lsp` report failures that stop the check before any file is checked: a path that does not resolve, a source that cannot be read, or a project scope that cannot be installed ([`early_failure::report`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/check/early_failure.rs#L29-L47) and its [three call sites](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/check/mod.rs#L196-L221); `fbb08821`). The failure is one error diagnostic at line 1, column 1, attributed to the first path or file (or `.` when there is none), with the original message minus its leading `error[...]:` prefix, and the exit status is 1. Its rule id is `type_check::<code>` when the message names a code, otherwise `check::project`. A clean file still prints `[]`. The human reporter is unchanged and prints the message to stderr. The codes inside these rule ids are the reference compiler’s own assignments and do not all match the catalog in [`spec/v1.0/errors.md`](../../spec/v1.0/errors.md). | Verified from source in `src/check/early_failure.rs` and `src/check/mod.rs`. Tests: `tests/check_reporter_early_failure.rs` (an unresolvable path under both reporters, a clean file still printing `[]`, and, with `cross-module-imports`, a missing project and a sibling module that does not parse) and unit tests in `early_failure.rs` for the rule-id derivation. | Receipt **UNKNOWN**: no `mindc check` run on an artifact is attached. Limits: the project-scope case needs a compiler built with `cross-module-imports`; line 1, column 1 is a placeholder position, not a location in the source; `check::project` is not a catalog error code; `mindc check --fix` has its own driver that still prints these failures to stderr only. |
| MLIR toolchain | Runnable artifacts on the MLIR path (the default at that reference) need `mlir-opt`, `mlir-translate` and `clang` on `PATH`, or the `MLIR_OPT`, `MLIR_TRANSLATE` and `CLANG` environment variables ([`resolve_tools`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/eval/mlir_build.rs#L88-L117)). The compiler’s README and `docs/install.md` name LLVM/MLIR 20, the version its CI builds and tests with, and state that MLIR 18 cannot bufferize a tensor carried across a loop or returned from several exits. At this reference, in a build with the `mlir-build` feature, a missing tool is reported as `tool not found: <tool>`; the single-file `--emit-obj` and `--emit-shared` paths print only that. In a project build of a CPU executable that is refused because a module could not be compiled natively, the refusal also says the tool is not on `PATH` and names the newest copy of it installed under `/usr/lib/llvm-<N>/bin`, or tells the reader to install LLVM/MLIR 20 when there is none (`src/project/mod.rs` `link_binary`). An `mlir-opt` failure on MLIR older than 20 that mentions bufferization gets an appended note ([`src/diagnostics/toolchain.rs`](https://github.com/star-ga/mind/blob/7831998b07a23d3c973d56505aa761a696ea8df9/src/diagnostics/toolchain.rs#L22-L114); `3f9b80df`). This is a build-toolchain requirement; it is unrelated to the JIT-adapter LLVM version in [`spec/v1.0/runtime.md`](../../spec/v1.0/runtime.md). | Verified from source. The MLIR 18 limitation is the compiler’s own statement; it is backed by a unit test of the note (`notes_only_a_bufferization_failure_below_the_minimum`), not by a run on MLIR 18. `tests/mlir_toolchain_diagnostics.rs` covers the missing-`mlir-opt` message and returns early on a host with an unversioned `mlir-opt` in `/usr/bin`. | Receipt **UNKNOWN**: no build on a named LLVM/MLIR version is attached. A source reference does not show which MLIR version an artifact was built or run with; record it in `substrate`. |
| Tensor surface versus exports | [`std/tensor.md`](../../std/tensor.md) is an informative page; the normative tensor surface is [the `tensor` module](../../spec/v1.0/stdlib.md#tensor-module). The compiler’s bundled `std/*.mind` export inventory is a separate implementation fact; at this reference it does not contain `std/tensor.mind`. | Separation verified from the two public trees. | A compiled `std::tensor` export and runnable tensor artifact require their own feature, command, and test receipts; status is **UNKNOWN** here. |

## Comparative performance claims

Historical numbers in `STATUS.md` and the benchmark documents are retained as
historical reports. A new comparison is publishable only when each side has a bound source/configuration reference and both use comparable
algorithms, input vectors, precision, optimization settings, thread counts,
substrate, warm-up and measurement protocol. Report unavoidable configuration
differences explicitly. Record the exact artifact SHA and
command for each side. A source SHA by itself cannot reproduce a performance
number, so new values without those fields are **UNKNOWN**.

| Required field | Required value |
| --- | --- |
| Source and artifact | Full source SHA plus artifact filename and digest for every side |
| Features/configuration | Exact compiler features, optimization flags, runtime/library versions |
| Workload | Fixture/input digest, shape, precision, and correctness result |
| Measurement | Command, host/target substrate, warm-up, repetitions, statistic, timestamp |

## Migration inventory

The #306 byte-store migration is closed at the source level for the named
modules. The current sources use byte stores for byte-buffer sites while keeping
aligned `__mind_store_i64` writes for words and record fields; the migration
commit is [`a664a71e`](https://github.com/star-ga/mind/commit/a664a71e), and the
source is present at the reference SHA above. This does not substitute for a
fresh executable or cross-substrate receipt.

| Item | Current public evidence | Remaining evidence |
| --- | --- | --- |
| `std.string` byte writes | `__mind_store_i8` at byte-buffer call sites | Runnable and artifact receipt **UNKNOWN** |
| `std.sha256` byte-buffer writes | `__mind_store_i8` for message/output byte positions; aligned state words remain i64 | KAT and artifact receipt **UNKNOWN** |
| `std.toml` byte writes | `__mind_store_i8` for byte copy/append; aligned headers/handles remain i64 | Parser/runtime receipt **UNKNOWN** |

## Evidence record

Use one record per gate, benchmark side, or migration verification:

```text
source_sha      = <full public commit>
features        = <exact feature set, or none>
artifact        = <filename and SHA-256, or UNKNOWN>
command         = <complete command>
substrate       = <host/target and relevant runtime/tool versions>
timestamp       = <UTC>
input           = <fixture/vector digest, if applicable>
expected        = <contract>
observed        = <result and exit status>
verdict         = PASS | FAIL | UNKNOWN
limits          = <scope, skipped checks, or configuration differences>
```

Do not promote **UNKNOWN** to PASS from a constructor, help string, source
listing, or capability advertisement alone.
