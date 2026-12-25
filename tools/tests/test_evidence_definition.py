"""The evidence definitions of the specification agree with artifacts that mindc wrote.

The vectors are in spec/v1.0/vectors/evidence/. This file reads them with the rules of
ir-stability.md and security.md alone.
"""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "spec" / "v1.0"
VECTORS = SPEC / "vectors" / "evidence"


def uleb(buf, at):
    value = shift = 0
    while True:
        byte = buf[at]
        at += 1
        value |= (byte & 0x7F) << shift
        shift += 7
        if byte < 0x80:
            return value, at


def epilogue(artifact, body):
    """The MAP entries after the body: {key: value}."""
    assert artifact.startswith(body)
    rest = artifact[len(body):]
    assert rest[0] == 0x4D, "the epilogue starts with the sentinel"
    count, at = uleb(rest, 1)
    entries = {}
    for _ in range(count):
        length, at = uleb(rest, at)
        key = rest[at:at + length].decode()
        at += length
        tag = rest[at]
        value, at = uleb(rest, at + 1)
        if tag != 1:
            value, at = rest[at:at + value], at + value
        entries[key] = value
    assert at == len(rest), "no byte follows the epilogue"
    return entries


def vectors():
    return json.loads((VECTORS / "vectors.json").read_text(encoding="utf-8"))["vectors"]


def read(name):
    return (VECTORS / name).read_bytes()


def test_the_trace_hash_is_the_sha_256_of_the_body_bytes_alone():
    for vector in vectors():
        body = read(vector["body"])
        entries = epilogue(read(vector["artifact"]), body)
        assert body[:4] == b"MIC3"
        assert entries["evidence_chain.trace_hash"] == hashlib.sha256(body).digest(), vector["artifact"]


def test_a_changed_body_with_its_own_hash_is_intact_and_its_origin_is_not_shown():
    rows = {vector["artifact"]: vector for vector in vectors()}
    assert read("changed.mic3") != read("evidence.mic3")
    assert not any(k.startswith("signature.") for k in epilogue(read("changed.mic3"), read("body-changed.mic3")))
    assert rows["changed.mic3"]["verify_without_key"] == "structurally intact, origin not shown"


def test_a_hybrid_artifact_with_one_leg_removed_and_another_tag_is_refused():
    rows = {vector["artifact"]: vector for vector in vectors()}
    full = epilogue(read("hybrid.mic3"), read("body.mic3"))
    cut = epilogue(read("leg-removed.mic3"), read("body.mic3"))
    assert full["signature.scheme"] == b"pqc-hybrid-ml-dsa-87-slh-dsa-256s"
    assert cut["signature.scheme"] != full["signature.scheme"]
    assert "signature.slhdsa" in full and "signature.slhdsa" not in cut
    assert rows["leg-removed.mic3"]["verify_without_key"] == "refused"
    conformance = (SPEC / "conformance.md").read_text(encoding="utf-8")
    assert "vectors/evidence/leg-removed.mic3" in conformance


def test_each_definition_of_the_representation_table_is_a_section_of_this_repository():
    text = (SPEC / "ir-stability.md").read_text(encoding="utf-8")
    row = next(line for line in text.splitlines() if line.startswith("| `mic@3`"))
    link = re.search(r"\]\(#([a-z0-9_-]+)\)", row)
    assert link, "the mic@3 row links to its definition"
    anchors = {re.sub(r"[^a-z0-9 _-]", "", head.lower()).replace(" ", "-")
               for head in re.findall(r"^#+ (.+)$", text, re.M)}
    assert link[1] in anchors


def test_the_signature_rules_say_what_is_signed_and_what_is_trusted():
    security = (SPEC / "security.md").read_text(encoding="utf-8")
    assert "A key that travels in the artifact is never a trusted key." in " ".join(security.split())
    detached = (ROOT / "spec" / "mic" / "mic2.1-spec.md").read_text(encoding="utf-8")
    appendix = detached[detached.index("## Appendix A."):]
    assert "signature.scheme" in appendix
    assert not re.search(r"\bMUST\b|\bSHOULD\b", appendix), "a retired surface sets no requirement"


def words(path):
    return " ".join((ROOT / path).read_text(encoding="utf-8").split())


def test_the_hash_input_ends_where_the_body_grammar_ends_and_not_at_a_byte_value():
    bodies = [read(vector["body"]) for vector in vectors()]
    assert all(body[0] == 0x4D for body in bodies), "the body itself starts with the sentinel value"
    text = words("spec/v1.0/ir-stability.md")
    assert "before `0x4D`" not in text
    assert "from the first byte of `MIC3` to the end of the body" in text
    assert "A reader does not search for the byte `0x4D`" in text


def test_the_schema_entry_follows_the_toolchain_string_in_every_chapter():
    form = re.compile(r"[0-9][0-9A-Za-z.-]{0,31}\+(?:[0-9a-f]{40}(?:-dirty)?|unknown)")
    for vector in vectors():
        entries = epilogue(read(vector["artifact"]), read(vector["body"]))
        toolchain = entries["evidence_chain.toolchain"].decode()
        schema = entries["evidence_chain.schema"] >> 1  # an integer is stored in its zigzag form
        assert schema == (2 if form.fullmatch(toolchain) else 1), toolchain
    fixed = re.compile(r"schema=1\b|`evidence_chain\.schema`\s*\|\s*Integer `1`")
    wrong = [page.name for page in SPEC.rglob("*.md") if fixed.search(page.read_text(encoding="utf-8"))]
    assert not wrong, wrong
    assert "`2` when `toolchain` has the form" in words("spec/v1.0/ir-stability.md")


def test_the_float_tier_rfc_does_not_say_that_the_check_shows_who_made_an_artifact():
    text = words("design/rfcs/0022-float-determinism-enforcement.md")
    assert "The check does not show who made an artifact" in text
    assert not re.search(r"tampered[^.]*cannot pass", text, re.I), "a changed body with a new hash does pass"
