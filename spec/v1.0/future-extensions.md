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

# Future Extensions (Informative)

This chapter is **informative**. It makes no rule. It gives the state of each extension and keeps the design text of
the ones that are not in the language. The statements about the compiler are about `mindc` 0.10.9.

## State of each entry

| State | Meaning |
|-------|---------|
| In the language | Another chapter decides it. |
| Partly in the language | A part is in the language or the compiler. The rest is not. |
| Planned | It is to be done. It is not done. |
| Proposal | A design text. No decision is made. |
| Not planned | It is decided that it will not be done. |

| Entry | State |
|-------|-------|
| [Enums, constants and unsigned integers](#systems-programming-primitives) | In the language |
| [Static traits](#static-traits) | In the language |
| [Closures and function values](#closures-and-function-values) | Partly in the language |
| [Generics](#generics) | Partly in the language |
| [Slices and byte slices](#slices-and-byte-slices) | Partly in the language |
| [Dynamic collections](#dynamic-collections) | Partly in the language |
| [Neuroscience and brain-computer interfaces](#neuroscience--brain-computer-interfaces) | Proposal |
| [API interoperability](#1-extended-model-and-api-interoperability-informative) | Proposal |
| [Distributed execution in the language](#2-distributed-execution-and-scalability) | Proposal |
| [Data pipelines](#3-data-pipeline-integration-informative) | Proposal |
| [Deployment configuration](#deployment-environment-support) | Proposal |
| [Language profiles](#language-profiles) | Planned |
| [Statement-level profile conditions, run-time profile detection, links across profiles](#design-rules-of-the-profiles) | Not planned |
| [Embedded SI and TinyML](#embedded-si--tinyml) | Proposal |
| [Safety-critical systems](#safety-critical-systems) | Proposal |
| [Transpilers and proof assistance](#phase-1-bridge-tooling-for-python-developers) | Proposal |
| [Certified library and model adapters](#phase-2-verified-standard-library-model-zoo) | Proposal |
| [Verification of large models](#phase-3-scalable-verification-for-large-models) | Proposal |
| [Hardware targets](#phase-4-hardware--cloud-verification) | See the table of targets |
| [Verification as a service](#42-verification-as-a-service-vaas) | Proposal |
| [Regulatory alignment kits](#phase-5-regulatory-alignment-kits) | Proposal |

## Purpose

Future extensions allow MIND to evolve beyond the Core v1 baseline while maintaining:

1. **Backward compatibility**: Core v1 programs continue to work unchanged
2. **Opt-in adoption**: Extensions are feature-gated or in separate modules
3. **Specification clarity**: Core semantics remain stable while extensions evolve
4. **Domain expertise**: Specialized features use the strengths of MIND in specific domains

---

## Deferred Core Language Features

Each entry below was once listed here as deferred. Its state is given now.

Each of these extensions must keep the determinism contract (see [`determinism.md`](../../determinism.md)).

### Static traits

**State: In the language.** `trait` and `impl T for S` are part of Core v1, and `dyn Trait` is not a form of the
language. [Types](./types.md#traits-and-generics) decides them.

### Closures and function values

**State: Partly in the language.** In: [one closure form](./language.md#closure-binding), with one capture and one
parameter. Not in: every other closure form, function values and higher-order functions. The name of a function or of
a closure is no value, and the compiler refuses it with
[`E2037`](./errors.md#e2037-function-name-used-as-a-value). Function values are a proposal.

### Generics

**State: Partly in the language.** In the compiler: a function with type parameters over scalar types. Release 0.10.9
takes one, two and three type parameters. Core v1 does not require this form
([Types](./types.md#traits-and-generics)). Not in: generic structs (the compiler refuses them) and trait bounds. The
designs are drafts that are not accepted:
[RFC 0023](../../design/rfcs/0023-type-parameters-on-user-types.md) and
[RFC 0027](../../design/rfcs/0027-function-generics.md).

### Slices and byte slices

**State: Partly in the language.** In the compiler: the parameters `&[T]` and `&mut [T]`, an extension of Core v1
with [precise limits](./types.md#slice-call-implementation-boundary). A `&[i64]` parameter takes a growable sequence
of `i64`. Not in: a general byte-slice type with lifetime and alias rules. It is a proposal (see
[Systems Programming Primitives](#systems-programming-primitives)).

### Dynamic collections

**State: Partly in the language.** In: the growable sequence `Vec<T>`, the map `Map<K, V>` and `String`
([Types](./types.md#type-formation), [Memory model](./memory.md#records-and-containers)). In release 0.10.9, which
also reads the spellings `array<T>` and `map<K, V>`:

- A sequence grows and shrinks. It holds `i64`, `String`, structs, enums, `Option` or other sequences.
- A map has `i64` or `String` keys. An insert replaces the value of a key. `for k in m` walks the keys.
- The native back end builds `array<i64>` and an `array` of structs. A sequence of other elements, the spelling `Vec<T>`
  and a map need `--backend mlir`.

Not in: a release point for a container, and a hash index in `std.map`
([Standard library](./stdlib.md#four-pure-mind-modules)).

---

## Neuroscience & Brain-Computer Interfaces

**State: Proposal.** None of the types, modules or targets of this section is in the language.

### Motivation

Static shapes, reverse-mode autodiff and deterministic execution are useful for real-time neural signal processing
and brain-computer interface (BCI) applications. These applications require:

- **Low-latency inference**: Real-time decoding for invasive BCI systems (implants, ECoG arrays)
- **Multi-channel time-series processing**: Native operations on neural data with Channel × Time × Batch structure
- **On-device adaptation**: Gradient-based decoder optimization on resource-constrained BCI hardware
- **Reproducibility**: Deterministic builds for regulated medical devices and peer-reviewed neuroscience
- **Safety-critical execution**: Memory safety and verified execution for implanted medical devices

### Proposed Extensions

#### 1. Neural Time-Series Tensor Types (Informative)

**Concept**: Specialized tensor layouts for multi-channel neural recordings:

```text
// Not Core v1: proposed syntax (not yet implemented)
type NeuroSignal<Elem, C: i64, T: i64, B: i64> = Tensor<Elem, [C, T, B]>
  with layout = ChannelTimeBatch
  where C = channels, T = time_samples, B = trials/batches
```

**Rationale**:
- Neural data has a Channel × Time structure
- Explicit layout hints allow optimizations for time-series locality
- Compatible with Core v1 tensor semantics (annotated shape metadata)

**Shape inference considerations**:
- Broadcasting preserves channel and time semantics (for example, a bias per channel broadcasts over time)
- Reductions typically sum or average over trials and keep the channel-time structure
- Convolutions along the time axis do temporal filtering

#### 2. Standard Library Module: `mind::neuro` (Future)

**Proposed module hierarchy**:

```text
mind::neuro::
  filters::     # bandpass, notch, independent component analysis
  features::    # common spatial patterns, wavelet transform, spectral power
  decoders::    # Kalman decoder, recurrent decoder
  io::          # loaders for the neural data formats EDF, GDF and NWB
```

**Implementation considerations**:
- All operations compatible with Core v1 autodiff (differentiable where meaningful)
- Component analysis uses standard linear algebra (eigendecomposition, SVD)
- Wavelet and spectral operations use an FFT (a possible extension of the `math` module)
- IO functions return standard tensors plus metadata (no new fundamental types)

#### 3. Performance Requirements for BCI

The latency and throughput budgets of each application class are not set.

**Compiler optimizations needed**:
- Loop fusion for filter chains (bandpass, notch, feature extraction)
- Circular buffers for streaming inference (no new allocation of tensors)
- Fixed-point arithmetic for embedded targets (int8 and int16 quantization)
- SIMD vectorization for multi-channel operations

#### 4. Determinism and Reproducibility

**Neuroscience requirements**:

BCI and neuroscience applications have stricter determinism requirements than typical ML workloads:

1. **Bitwise reproducibility** (target for this profile): Same input data produces identical decoder outputs across:
   - Compiler versions (MIND 1.x series)
   - Hardware targets. Today: the integer and Q16.16 fixed-point path is bit-identical on the proven CPU set (x86 and ARM). Scalar IEEE-754 `f64`/`f32` on the strict no-FMA path is run-to-run bit-identical and verified byte-identical on x86_64 and ARM64 hardware (CPU measured, [Numeric precision](./stdlib.md#numeric-precision)). GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result, https://star.ga/research/naes-t1, as read on 1 December 2026). Each `f32`/`f64` sum or product that [Order of a sum](./ir.md#order-of-a-sum) names MUST have one order on every target. RISC-V coverage is a target of this profile and is not done
   - Runtime configurations (single-threaded, multi-threaded with the same seed)

2. **Regulatory compliance**: A medical device of a high risk class needs:
   - Verified compilation (no undefined behavior)
   - Traceable builds (source hash to binary hash mapping)
   - Audit logs for decoder updates

3. **Peer review**: A published study that uses a MIND decoder needs:
   - Exact replication of results from source code
   - Verification against reported metrics

**What exists today**: a MIND program is deterministic by default, and the compiler refuses a program that calls a
source of non-determinism unless the build passes `--allow-nondeterministic`
([Determinism](../../determinism.md)). Scalar `f32`/`f64` arithmetic (+ − × ÷ √) on the strict path is bit-exact.
Transcendental functions have the tolerances of [Numeric precision](./stdlib.md#numeric-precision);
correctly rounded implementations are on the roadmap.

#### 5. Integration with Existing Features

| MIND Feature | BCI Application |
|--------------|-----------------|
| **Static shapes** | Multi-channel arrays known at compile time |
| **Autodiff** | Train filter parameters, adapt decoders with gradient descent |
| **MLIR lowering** | Fuse filter chains into tight loops (proposed) |
| **Edge runtime** | Deploy to small processors in implanted devices (proposed) |
| **Determinism** | Reproducible research and peer review |

---

## Full-Stack Development Support

### Motivation

Applications of Super Intelligence (SI) need model inference, backend services and data infrastructure to work
together:

- **Service interoperability**: MIND models communicate with backend services, middleware and external APIs
- **Scalable computation**: Distributed training and inference across nodes and devices
- **Data pipeline integration**: Connections to data sources and streaming platforms
- **Deployment flexibility**: Cloud, on-premises and hybrid environments

### Proposed Extensions

#### 1. Extended Model and API Interoperability (Informative)

**State: Proposal.** The syntax below is not in the language. The standard library has an HTTPS module with a narrow
profile ([Cryptographic and protocol modules](./stdlib.md#cryptographic--protocol-primitive-modules-informative--implementation-status)).

```text
// Not Core v1: proposed syntax (not yet implemented)
@api(protocol = "rest", endpoint = "/v1/inference")
fn serve_model(input: Tensor<f32, [B, 784]>) -> Tensor<f32, [B, 10]> {
    model.forward(input)
}

// Service definition for remote procedure calls
@grpc(service = "InferenceService")
fn predict(request: InferenceRequest) -> InferenceResponse {
    // Model inference with automatic serialization
}

// Middleware integration
@middleware(layer = "auth", priority = 1)
fn authenticated_inference(ctx: Context, input: Tensor) -> Result<Tensor, Error> {
    // Inference with middleware pipeline
}
```

**Protocols of the proposal**: REST/HTTP, gRPC, WebSocket and GraphQL.

**Implementation considerations**:
- Protocol handlers as standard library modules (`mind::api::rest`, `mind::api::grpc`)
- Automatic serialization for common formats (JSON, Protocol Buffers, MessagePack)
- Compatible with the Core v1 type system (tensors serialize to nested arrays)
- Asynchronous execution for non-blocking input and output

#### 2. Distributed Execution and Scalability

**State: Proposal** for the language syntax. The commercial `mind-runtime` has distributed execution today
(collectives, ring all-reduce, pipeline parallelism), under a commercial license
([Distributed execution](./runtime.md#distributed-execution)). Its **bit-identical** form (fixed reduction order) is
planned and is not done.

```text
// Not Core v1: proposed surface syntax
@distributed(strategy = "data_parallel", nodes = 8)
fn train_distributed(data: Dataset, model: Model) -> Model {
    // Automatic gradient synchronization across nodes
}

// Pipeline parallelism for large models
@pipeline(stages = 4, micro_batches = 8)
fn forward_pipeline(input: Tensor<f32, [B, D]>) -> Tensor<f32, [B, C]> {
    // Model split across pipeline stages
}

// Tensor parallelism for matrix operations
@tensor_parallel(dim = 1, shards = 4)
fn large_matmul(a: Tensor<f32, [M, K]>, b: Tensor<f32, [K, N]>) -> Tensor<f32, [M, N]> {
    matmul(a, b)
}
```

**Parallelism strategies**:

| Strategy | Description | Best For |
|----------|-------------|----------|
| Data Parallel | Replicate model, partition data | Large datasets, small and medium models |
| Pipeline Parallel | Partition model across stages | Models that do not fit on one device |
| Tensor Parallel | Shard tensors across devices | Very large matrix operations |
| Hybrid | Combine strategies | Large models with large datasets |

**Proposed standard library module**: `mind::distributed::`

```text
mind::distributed::
  collectives::    # allreduce, allgather, reduce_scatter, broadcast
  strategies::     # data_parallel, pipeline_parallel, tensor_parallel
  sync::           # barrier, checkpoint, load_checkpoint
```

#### 3. Data Pipeline Integration (Informative)

**State: Proposal.**

```text
// Not Core v1: proposed syntax (not yet implemented)
@stream(source = "queue", topic = "events", group = "inference")
fn process_stream(event: Event) -> Prediction {
    model.predict(event.features)
}

@datasource(type = "database", connection = "main_db")
fn load_training_data(query: String) -> Dataset {
    // Execute query and return as typed dataset
}

@batch(cluster = "analytics")
fn batch_inference(data: DataFrame) -> DataFrame {
    // Note: a closure as an argument is a proposal; the language refuses it (E1105)
    data.map(|row| model.predict(row.features))
}
```

**Connector classes of the proposal**: event streams, batch engines, databases, caches, object storage and columnar
file formats.

**Proposed standard library module**: `mind::data::`

```text
mind::data::
  streaming::      # consumers and producers of event streams
  batch::          # batch engines, columnar and CSV input
  connectors::     # database and cache connection pools
  formats::        # serialization of tensors and datasets
```

### Deployment Environment Support

**State: Proposal.**

| Environment | Description | Key Features |
|-------------|-------------|--------------|
| Cloud-native | Clusters, serverless | Auto-scaling, container orchestration |
| On-premises | Enterprise data centers | Data sovereignty, custom hardware |
| Hybrid | Mixed cloud and on-premises | Workload portability, burst capacity |
| Edge | IoT devices, mobile | Low latency, offline capability |

**Configuration example**:

```text
// Not Core v1: proposed syntax (not yet implemented)
@deploy(environment = "cluster", replicas = 3, autoscale = true)
@resources(cpu = "2", memory = "4Gi", gpu = "1")
fn inference_service(config: ServiceConfig) -> Service {
    // Model serving with auto-scaling
}
```

### Integration with Existing Features

| MIND Feature | Full-Stack Application |
|--------------|------------------------|
| **Static shapes** | API schema generation |
| **Type safety** | Type checking from data source to model output |
| **Autodiff** | Online learning with streaming data |
| **MLIR lowering** | Execution on several backends |
| **FFI** | Integration with existing service frameworks ([FFI](./ffi.md)) |

---

## Language Profiles

**State: Planned.** Release 0.10.9 accepts `mindc --profile=default|systems|embedded`, and the profile is part of the
compile cache key. It does not yet remove any part of the standard library.

### Decision: One language, three profiles. No split.

The three profiles share the parser, the type checker, the IR, the MLIR pipeline and the backends. They differ only in
the parts of the standard library that are in scope. This is a feature gate, like `#![no_std]` in another language.
It does not fork the language and it serves consumers that use no tensors.

| Profile | Tensor stdlib | Q16.16 + governance | Heap | Use cases |
|---------|---------------|---------------------|------|-----------|
| `default` | ✅ full | ✅ | ✅ | training and inference runtimes, governed inference servers |
| `systems` | stripped | ✅ | ✅ | governance frameworks, agent control planes, repository tools |
| `embedded` | stripped | ✅ | ❌ | safety-critical control loops, decision kernels |

### Why profiles, not a sister language

* Two front ends double the maintenance work. One front end with two standard libraries is one language with
  profiles.
* Every consumer uses a subset of MIND. A split would make each one choose a side. With profiles they all get the
  same compiler upgrades.

### Implementation outline

* A profile type in the compiler with three variants.
* The parser does not change.
* Name resolution gates: standard library items annotated with `#[profile(default)]` or
  `#[profile(default | systems)]` are filtered before they enter the resolution table.
* Items that use the heap carry `#[profile(default | systems)]`, so `--profile=embedded` refuses them at type check.
* The profile is stamped into the header of the binary artifact, so that a loader can refuse to link a tensor artifact
  into an embedded binary.

The frontend timings of the profiles are not measured. The published timings are in [Performance](./performance.md).
Profile gating must keep the compile cache correct: the profile is part of the cache key, so a build never takes an
entry of another profile.

### Design rules of the profiles

| Risk | What it looks like | Rule of the design |
|------|--------------------|--------------------|
| Many feature flags | Per-statement `#[cfg(profile = "ai")]` checks during parse and type check | Profiles gate at **module level** only. Statement-level conditions are not part of the surface. |
| Conditional code generation | One IR with both paths and run-time dispatch | The profile is a **compile-time constant**. Dead branches are removed before MLIR lowering. |
| Type inference over all features | The type checker considers tensor types that are not used | The profile defines the **type universe at compiler start**. |

**State: Not planned**, for each of these:

- Statement-level conditional compilation per function.
- Run-time profile detection. A compiled binary carries no dispatch table of profiles.
- Links across profiles. A `systems` artifact cannot be linked into an `embedded` binary, and the reverse.

---

## Systems Programming Primitives

### Motivation

Deployment needs systems constructs for governance, access control and deterministic policy enforcement.

**State: In the language** for enums, constants and unsigned integers. `enum` (with payload variants, written
numbers and `match`), `const` and the integer types up to 64 bits are decided by
[Items and modules](./language.md#items-and-modules), [Numbers of variants](./language.md#numbers-of-variants) and
[Type formation](./types.md#type-formation).

**State: Proposal** for a general byte-slice type. It was deferred, with byte-level work to be done in helper
functions behind the [FFI](./ffi.md). It has no lifetime or alias-exclusivity rules. A string literal with a `b`
prefix is not a form of the language ([Tokens](./lexical.md#tokens)). If the type is taken up, its grammar can be:

```ebnf
ByteSliceType = "&" , "[" , "u8" , "]" ;
ByteStringLiteral = "b" , '"' , { ByteChar } , '"' ;
```

### Reference Implementation

[`examples/policy.mind`](https://github.com/star-ga/mind/blob/main/examples/policy.mind) in the compiler repository is
an execution boundary kernel. It is an example of the goal: the file says that it does not build yet, because it uses
struct fields of the type `&[u8]`.

---

## Other Domain Extensions (Placeholder)

### Embedded SI & TinyML

**State: Proposal.**

- Quantization-aware training primitives (fake quantization, symmetric and asymmetric quantization)
- Model compression (pruning, knowledge distillation)
- Hardware-specific intrinsics (Arm MVE, RISC-V vector extensions)

### Safety-Critical Systems

**State: Proposal.**

- Formal verification hooks (proof-carrying code annotations)
- Bounded arithmetic (saturation, overflow traps)
- Worst-case execution time (WCET) analysis

---

<a id="ecosystem-evolution-roadmap-2026"></a>

## Ecosystem Evolution Roadmap

This section holds proposals to widen the use of MIND from safety-critical tools to high-assurance SI. No dates or
targets are set.

### Current Limitations Addressed

| Limitation | Impact | Priority |
|------------|--------|----------|
| Limited pre-trained model support | Teams define constraints for existing architectures by hand | High |
| High entry barrier (formal methods expertise) | Talent gap for adoption | High |
| Solver scaling for large models | Verification timeouts | High |
| Tooling polish against common IDEs | Developer experience gap | Medium |
| Regulatory documentation burden | Manual audit trail generation | Medium |

### Phase 1: Bridge Tooling for Python Developers

**State: Proposal.**

**Goal**: Lower the expertise barrier between data scientists who work in Python and formal verification.

#### 1.1 Transpiler Plugins

Transpilers for common subsets of the main Python model frameworks:

- Automatic suggestion of refinement types from code structure
- Shape inference from traced execution
- Warnings for dynamic patterns that cannot be proven

#### 1.2 SI-Assisted Proof Generation

Assistance from a language model for formal verification: suggested predicates, explanations of an unsatisfiable
result in natural language, and suggested fixes.

### Phase 2: Verified Standard Library (Model Zoo)

**State: Proposal.**

**Goal**: A base of pre-certified components.

#### 2.1 Certified Primitive Library

Neural network layers (convolution, self-attention, layer norm, linear) and activations (ReLU, GELU, softmax) with
formal proofs of stability and numerical bounds. The proofs compose, and the documentation gives proof sketches for
audit.

#### 2.2 Model Adapters

Import of weights from public model collections, with safety wrappers:

```text
// Not Core v1: proposed syntax (not yet implemented)
@verified_adapter(source = "model_hub", model = "encoder_base")
@output_constraint(|logits| logits.abs().max() < 100.0)
fn safe_encoder(input: TokenIds) -> Logits {
    // Weights imported, wrapped in a safety envelope
}
```

- Automatic safety wrapper with configurable constraints
- Run-time monitoring for constraint violations during inference

### Phase 3: Scalable Verification for Large Models

**State: Proposal.**

**Goal**: Verification of very large models without solver timeouts.

#### 3.1 Abstract Interpretation Layers

| Level | Method | Precision | Speed | Use Case |
|-------|--------|-----------|-------|----------|
| L0 | Type checking only | Low | Instant | Rapid prototyping |
| L1 | Abstract interpretation | Medium | Fast | Development iteration |
| L2 | Bounded model checking | High | Moderate | Pre-deployment |
| L3 | Full SMT verification | Exact | Slow | Safety certification |

#### 3.2 Incremental Verification

Only the changed parts of a model are verified again:

- **Dependency tracking**: which proofs depend on which module components
- **Proof caching**: successful proofs keyed by content hash
- **Delta verification**: proofs of unchanged layers are used again

### Phase 4: Hardware & Cloud Verification

**State: see the table of targets** for the hardware, and the entry below for verification as a service.

#### 4.1 Next-Generation Accelerator Support

The open compiler `mindc` emits code for the CPU. `mindc build --target` takes the names `cpu`, `gpu`, `tpu`, `npu`,
`lpu`, `dpu`, `fpga` and `cerebras`. Backends for GPUs and accelerators belong to the commercial `mind-runtime`, under
a commercial license. **Bit-identical determinism** of every operation across these targets is
planned and is not done.

#### 4.1.1 Full Accelerator Class Coverage

| Target | `--target` name | State | What holds |
|--------|-----------------|-------|------------|
| CPU (x86, ARM) | `cpu` | Done | The open compiler emits it. Bit-identity is measured on x86 and ARM. |
| CPU (RISC-V) | `cpu` | Planned | Not measured. |
| GPU | `gpu` | Partly done | Name in the compiler. The backend is in `mind-runtime`. See the measurement below. |
| TPU | `tpu` | Planned | Name in the compiler. A program built by `mindc` for it is planned. See the measurement below. |
| NPU | `npu` | Planned | Name in the compiler. A program built by `mindc` for it is planned. See the measurement below. |
| LPU | `lpu` | Planned | Name in the compiler. A program built by `mindc` for it is planned. |
| DPU | `dpu` | Planned | Name in the compiler. A program built by `mindc` for it is planned. |
| FPGA | `fpga` | Planned | Name in the compiler. A program built by `mindc` for it is planned. |
| Cerebras (wafer-scale) | `cerebras` | Planned | Name in the compiler. A program built by `mindc` for it is planned. |
| Custom ASIC | none | Planned | No target name in the compiler. |
| Tenstorrent | none | Planned | No target name in the compiler. |
| Graphcore IPU | none | Planned | No present cloud offer found. |
| SambaNova | none | Planned | Access is to a service with fixed models. No open low-level tools found. |
| Taalas | none | Planned | Access is to a service with fixed models. No open low-level tools found. |
| MatX | none | Planned | The vendor plans its first chip for 2027. |
| Intel Gaudi | none | Planned | Needs rented hardware. |
| Quantum | none | Proposal | A separate target with no determinism claim, because a measurement is random. |

**Tenstorrent.** Status: planned. Owned work: integer kernels from `mindc` for Wormhole and Blackhole, each with a
compute kernel, two data movement kernels and the host part; first the element-wise add and multiply of `i32` and the dot
product, then a matrix with `i16` weights times a vector. Acceptance: the program that `mindc` writes gives the SHA-256
of the CPU for 1,024 products, first in the simulator of the vendor, then on a card.

Measurement: GPU, TPU and NPU: one MIND program gives the same SHA-256 on CPU, GPU, TPU and NPU (published result,
https://star.ga/research/naes-t1, as read on 1 December 2026). That result is for one program.

Two small integer tests give the bits of the CPU on more chips, real, emulated and simulated:
[One result on many chips](../../conformance/chips/README.md) has the table, the programs and the limits of that result.
On most of those chips the code is written by hand and not by `mindc`.

For a target name other than `cpu`, `mindc FILE --target NAME` stops with `E6002`, because the open compiler holds no
backend for it. `mindc build` refuses these names too.

**Design goals** (not guarantees): the same `.mind` source compiles to each target, governance checks do not depend on
the backend, and a backend builds on a machine that does not have the vendor software, with a deterministic CPU
reference path when that software is not available.

#### 4.2 Verification-as-a-Service (VaaS)

**State: Proposal.** Cloud-based verification for complex models: submission of a job, its status and result, a cost
estimate, and several solver strategies in parallel.

### Phase 5: Regulatory Alignment Kits

**State: Proposal.**

**Goal**: Compliance documentation generated from formal proofs.

#### 5.1 Automated Audit Trails

| Standard | Domain | Documentation Generated |
|----------|--------|------------------------|
| ISO 26262 | Automotive | Integrity level assessment, fault tree analysis |
| IEC 62304 | Medical devices | Software safety classification |
| DO-178C | Aviation | Structural coverage, requirements traceability |
| FDA 510(k) | Medical SI | Substantial equivalence documentation |
| EU AI Act | General SI | Risk assessment, transparency reports |

#### 5.2 Policy-as-Code Integration

Organization-wide safety policies enforced at compile time:

```text
// Not Core v1: proposed syntax (not yet implemented)
// Safety policy file: safety-policy.mind
@organization_policy
policy CorporateSafety {
    // All models must have bounded outputs
    require output_bounded: forall model. |model.output| < MAX_OUTPUT

    // No model may use deprecated layers
    forbid deprecated_layers: ["BatchNorm1d", "Dropout"]

    // Minimum verification level for production
    require verification_level: L2

    // Mandatory logging for all inference calls
    require audit_logging: true
}
```

---

## Extension Guidelines

When proposing new domain extensions:

1. **Justify with Core v1 limitations**: Show what cannot be expressed efficiently with existing features
2. **Maintain backward compatibility**: Extensions MUST NOT break Core v1 programs
3. **Provide opt-in mechanism**: Feature gates, separate modules, or explicit imports
4. **Define success criteria**: Performance targets, correctness requirements, adoption metrics
5. **Prototype first**: Implement as external library before proposing standard library inclusion

See [RFC process](../../design/rfc-process.md) for formal proposal procedure.

---

## Versioning

Future extensions follow the specification versioning policy:

- **Minor versions (v1.1, v1.2)**: MAY add new modules or functions to standard library
- **Feature gates**: Experimental extensions stay behind a feature gate until stable
- **Deprecation policy**: Extensions MAY be deprecated if superseded by better approaches
- **Breaking changes**: Major version bump (v2.0) required for incompatible changes

See [`versioning.md`](./versioning.md) for detailed policy.
