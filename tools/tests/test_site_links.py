import json
import shutil
import subprocess
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parent.parent / "site-links.js"

ROOT_FILES = ["STATUS.md", "design/rfcs/0024-impl-forms.md"]

# (page under docs/, body, expected body after the rewrite of the site build)
CASES = [
    ("rfcs/a.md", "[x](../../spec/v1.0/ir.md#core-ir)", "[x](../spec/v1.0/ir.md#core-ir)"),
    ("rfcs/a.md", "[x](../../design/rfcs/0024-impl-forms.md)", "[x](../design/rfcs/0024-impl-forms.md)"),
    ("rfcs/a.md", "[x](../../tests/conformance/syntax/README.md)", "[x](../tests/conformance/syntax/README.md)"),
    ("changelog.md", "[x](../STATUS.md) [y](../spec/v1.0/ir.md)", "[x](STATUS.md) [y](spec/v1.0/ir.md)"),
    # a link with an anchor to a root file: the anchor is kept, the file decides
    ("changelog.md", "[x](../design/rfcs/0024-impl-forms.md#static-rules)", "[x](design/rfcs/0024-impl-forms.md#static-rules)"),
    ("rfcs/a.md", "[x](../../STATUS.md#core-v1)", "[x](../STATUS.md#core-v1)"),
    # a path with a "." segment names the same published file
    ("rfcs/a.md", "[x](../../design/rfcs/./0024-impl-forms.md)", "[x](../design/rfcs/./0024-impl-forms.md)"),
    # not published from outside docs/: unchanged
    ("rfcs/a.md", "[x](../../design/rfcs/0099-other.md)", "[x](../../design/rfcs/0099-other.md)"),
    ("changelog.md", "[x](../README.md)", "[x](../README.md)"),
    # stays inside docs/, or leaves the repository: unchanged
    ("rfcs/a.md", "[x](../design/compiler.md) [y](./active.md)", "[x](../design/compiler.md) [y](./active.md)"),
    ("rfcs/a.md", "[x](../../../spec/v1.0/ir.md)", "[x](../../../spec/v1.0/ir.md)"),
    # a link inside docs/ whose rest, after as many characters as the prefix that leaves docs/, names a published file
    ("rfcs/a.md", "[x](sub/a/spec/v1.0/ir.md)", "[x](sub/a/spec/v1.0/ir.md)"),
    # a fenced code block is not changed
    ("rfcs/a.md", "```text\n[x](../../spec/v1.0/ir.md)\n```", "```text\n[x](../../spec/v1.0/ir.md)\n```"),
    ("rfcs/a.md", "~~~text\n[x](../../spec/v1.0/ir.md)\n~~~", "~~~text\n[x](../../spec/v1.0/ir.md)\n~~~"),
]

SCRIPT = """
const { makeIsPublished, rewriteDocsPage } = require(process.argv[1]);
const [rootFiles, cases] = JSON.parse(process.argv[2]);
const isPublished = makeIsPublished(rootFiles);
process.stdout.write(JSON.stringify(cases.map(([page, body]) => rewriteDocsPage(body, page, isPublished))));
"""

# (place in the site, place in the repository, body, expected body); the site holds spec/a.md, the repository also
# holds examples/ and examples/b.mind
HUB = "https://github.com/star-ga/mind-spec"
UNPUBLISHED = [
    ("STATUS.md", "STATUS.md", "[x](examples/b.mind)", f"[x]({HUB}/blob/main/examples/b.mind)"),
    ("STATUS.md", "STATUS.md", "[x](examples/)", f"[x]({HUB}/tree/main/examples)"),
    ("rfcs/a.md", "docs/rfcs/a.md", "[x](../../examples/b.mind#top)", f"[x]({HUB}/blob/main/examples/b.mind#top)"),
    # a page of docs/ stands at the top of the site: the path leaves the site, and a file check from there finds the repository
    ("changelog.md", "docs/changelog.md", "[x](../examples/b.mind)", f"[x]({HUB}/blob/main/examples/b.mind)"),
    # in the site, in neither place, an anchor, an address, a fenced block: unchanged
    ("STATUS.md", "STATUS.md", "[x](spec/a.md#y)", "[x](spec/a.md#y)"),
    ("STATUS.md", "STATUS.md", "[x](missing.md)", "[x](missing.md)"),
    ("STATUS.md", "STATUS.md", "[x](#top) [y](https://star.ga/examples)", "[x](#top) [y](https://star.ga/examples)"),
    ("STATUS.md", "STATUS.md", "```\n[x](examples/b.mind)\n```", "```\n[x](examples/b.mind)\n```"),
]

UNPUBLISHED_SCRIPT = """
const { rewriteUnpublished } = require(process.argv[1]);
const site = new Set(['spec/a.md', '../examples/b.mind']);
const repo = { 'spec/a.md': 'blob', 'examples': 'tree', 'examples/b.mind': 'blob' };
const cases = JSON.parse(process.argv[2]);
process.stdout.write(JSON.stringify(cases.map(([siteRel, repoRel, body]) =>
  rewriteUnpublished(body, siteRel, repoRel, (rel) => site.has(rel), (rel) => repo[rel] || null))));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class TestSiteLinks(unittest.TestCase):
    def test_unpublished_files_are_linked_on_github(self) -> None:
        arg = json.dumps([case[:3] for case in UNPUBLISHED])
        run = subprocess.run(
            ["node", "-e", UNPUBLISHED_SCRIPT, str(MODULE), arg], capture_output=True, text=True, check=True
        )
        for case, have in zip(UNPUBLISHED, json.loads(run.stdout), strict=True):
            with self.subTest(case=case[:3]):
                self.assertEqual(have, case[3])

    def test_docs_links_are_rewritten_to_the_published_place(self) -> None:
        arg = json.dumps([ROOT_FILES, [[page, body] for page, body, _ in CASES]])
        run = subprocess.run(["node", "-e", SCRIPT, str(MODULE), arg], capture_output=True, text=True, check=True)
        got = json.loads(run.stdout)
        for (page, body, want), have in zip(CASES, got):
            with self.subTest(page=page, body=body):
                self.assertEqual(have, want)


if __name__ == "__main__":
    unittest.main()
