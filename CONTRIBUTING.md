<!--
MIND Language Specification — Community Edition

Copyright 2025 STARGA Inc.
Licensed under the Apache License, Version 2.0 (the “License”);
you may not use this file except in compliance with the License.
You may obtain a copy of the License at:
    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an “AS IS” BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Contributing to MIND Spec

We welcome improvements to the specification, request-for-comments (RFCs), and supporting design notes. Contributions that fix typos, clarify language, add new sections, or report problems with the rendered site are all appreciated.

## Ways to contribute

- File an issue describing a bug in the language specification or runtime contracts.
- Propose an RFC for new language features or standard library behaviour.
- Improve documentation structure, navigation, and examples in the Docsify site.
- Help verify existing content by running the automated link checks.

## Before you start

1. Search the repository issues to avoid duplicates.
2. For larger changes, open an issue or discussion to collect feedback before writing a full proposal.
3. Keep contributions focused—smaller pull requests are easier to review quickly.

## Local preview of the Docsify site

The published site is powered by [Docsify](https://docsify.js.org). The pages link into `spec/`, so build the site
first and serve the result:

```bash
node tools/build-site.js
npx docsify-cli serve dist
```

Docsify will host the site at <http://localhost:3000> by default.

## Submitting a pull request

1. Fork the repository and create a feature branch from `main`.
2. Make your changes and add tests or documentation updates as needed.
3. Run the specification checks: `python3 -m pytest tools/tests -q`. If you have the `lychee` link checker, run
   `lychee --no-progress .`.
4. Push the branch and open a pull request that describes the motivation and impact of the change.

Pull requests are automatically checked by:

- **Link Check** – verifies links across the repository.
- **Specification checks** – runs the tests of `tools/tests`.

After a merge to `main`, **Pages** publishes the Docsify site to GitHub Pages.

Please ensure your contribution passes these checks to keep the documentation healthy.

## Security and responsible disclosure

Security reports should follow the process documented in [`SECURITY.md`](./SECURITY.md).
