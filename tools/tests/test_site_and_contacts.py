"""The published site loads fixed third-party files, and the security contact is one that receives mail."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSET = re.compile(r"<(?:script|link)\b[^>]*?(?:src|href)=\"(https?://[^\"]+)\"[^>]*>", re.S)
EXACT = re.compile(r"^https://cdn\.jsdelivr\.net/npm/(?:@[^/]+/)?[^@/]+@\d+\.\d+\.\d+/.+\.(?:js|css)$")


def loaded_from_elsewhere(html):
    return [(m[1], m[0]) for m in ASSET.finditer(html) if 'rel="canonical"' not in m[0]]


def test_each_file_of_another_host_has_an_exact_version_and_an_integrity_value():
    files = loaded_from_elsewhere((ROOT / "docs" / "index.html").read_text(encoding="utf-8"))
    assert files, "the page was read"
    for url, tag in files:
        assert EXACT.match(url), url
        assert re.search(r'integrity="sha384-[A-Za-z0-9+/]{64}"', tag), url
        assert 'crossorigin="anonymous"' in tag, url


def test_the_local_style_sheets_load_nothing_from_another_host():
    sheets = sorted((ROOT / "docs" / "_assets").glob("*.css"))
    assert sheets, "the style sheets were read"
    for sheet in sheets:
        assert not re.search(r"(?:@import|url\()\s*[\"']?(?:https?:)?//", sheet.read_text(encoding="utf-8")), sheet.name


def test_every_security_address_is_the_one_that_receives_mail():
    found = []
    for page in ROOT.rglob("*.md"):
        if "node_modules" not in page.parts and "dist" not in page.parts:
            found += [(page.name, a) for a in re.findall(r"security@[A-Za-z0-9.-]+[A-Za-z]", page.read_text(encoding="utf-8"))]
    assert found, "the contacts were read"
    assert {a for _, a in found} == {"security@star.ga"}, found


def test_workflows_name_actions_by_commit_and_the_page_build_holds_no_publish_right():
    workflows = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
    assert workflows
    for workflow in workflows:
        text = workflow.read_text(encoding="utf-8")
        for ref in re.findall(r"^\s*(?:-\s+)?uses:\s*([^\s#]+)", text, re.M):
            assert re.search(r"@[0-9a-f]{40}$", ref), f"{workflow.name}: {ref}"
        head = text.split("\njobs:", 1)[0]
        assert "\npermissions:" in head, workflow.name
        assert ": write" not in head, f"{workflow.name}: a write right for every job"
