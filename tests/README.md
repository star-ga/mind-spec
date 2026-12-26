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

# Conformance Test Corpus

This directory contains sample conformance tests in the format of
[`conformance.md`](../spec/v1.0/conformance.md#test-format). The golden test corpus is distributed with the reference
implementation at [`star-ga/mind`](https://github.com/star-ga/mind).

## Directory Structure

```
tests/
├── README.md                    # This file
└── conformance/                 # Sample conformance tests (YAML format)
    ├── lexical/                 # lexical rows (E1xxx)
    ├── syntax/                  # surface grammar rows (see syntax/README.md)
    ├── type_checker/            # type rows (E2xxx)
    ├── shapes/                  # shape rows (E3xxx)
    ├── ir_verification/         # IR verification rows (E4xxx)
    ├── autodiff/                # autodiff rows (E5xxx)
    └── runtime/                 # runtime rows (E6xxx)
```

## Test Format

Tests follow the YAML format specified in [`conformance.md`](../spec/v1.0/conformance.md):

```yaml
description: "Human-readable test description"
category: "lexical" | "syntax" | "type_checker" | "shapes" | "ir_verification" | "autodiff" | "runtime"
profile: "cpu" | "gpu"

input:
  source: |
    # MIND source or IR

expected:
  status: "success" | "error" | "stop"
  output: ...     # For success
  error: ...      # For errors
```

## Sample Tests

This repository includes representative sample tests for each error category.
These samples demonstrate the test format and expected behaviors but are not
exhaustive.

For full conformance testing, use the complete corpus from the reference
implementation.

## Running Tests

A row is a source with the expected result: check it with an implementation and compare. The command
`mindc conformance --profile cpu` of the reference compiler runs the corpus that is built into the compiler. It does
not read the YAML rows of this directory.

## Adding New Tests

When contributing new tests:

1. Follow the YAML format from conformance.md
2. Place in the appropriate category directory
3. Include clear description and expected output
4. Reference relevant specification sections in comments
5. Test on the reference implementation before submitting

## Relationship to Specification

Each test corresponds to specific normative requirements:

| Category | Spec Reference | Error Codes |
|----------|----------------|-------------|
| lexical | `spec/v1.0/lexical.md`, `grammar-lexical.ebnf` | E1001-E1010 |
| syntax | `spec/v1.0/grammar-syntax.ebnf`, `spec/v1.0/language.md`, `spec/v1.0/lexical.md` | the code that each row names |
| type_checker | `spec/v1.0/language.md`, `types.md` | E2xxx |
| shapes | `spec/v1.0/shapes.md` | E3001-E3019 |
| ir_verification | `spec/v1.0/ir.md` | E4001-E4008 |
| autodiff | `spec/v1.0/autodiff.md` | E5001-E5005 |
| runtime | `spec/v1.0/runtime.md` | E6001-E6010 |
