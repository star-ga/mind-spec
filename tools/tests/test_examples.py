import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
EXAMPLES = ROOT / "examples"
REFERENCE = re.compile(r"(spec/v1\.0/[\w.-]+)(?:#([\w-]+))?")

# Forms that Core v1 refuses, with the form to write.
OLD_FORMS = {
    r"^\s*(pub\s+)?import\s+\w+::": "import a.b;",
    r"^\s*use\s": "import a.b;",
    r"\b(axes|keepdims|strides|padding|shape)\s*=": "arguments by position",
    r"\bgrad\(\w+\)\(": "#[grad(g, p)]",
    r"\b(usize|isize)\b|\*(f32|f64|i32|i64)\b": "i64",
}


def code_of(text: str) -> str:
    return "\n".join(line.split("//", 1)[0] for line in text.splitlines())


def old_forms(text: str) -> list[str]:
    code = code_of(text)
    return [form for form in OLD_FORMS if re.search(form, code, re.MULTILINE)]


def anchors(path: Path) -> set[str]:
    found = set()
    for title in re.findall(r"^#+\s+(.+?)\s*$", path.read_text(encoding="utf-8"), re.MULTILINE):
        found.add(re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-"))
    return found


class TestExamples(unittest.TestCase):
    def test_every_file_is_in_the_guide(self) -> None:
        guide = (EXAMPLES / "README.md").read_text(encoding="utf-8")
        files = {
            path.relative_to(EXAMPLES).as_posix()
            for path in EXAMPLES.rglob("*")
            if path.is_file() and path.name != "README.md"
        }
        self.assertGreater(len(files), 10)
        self.assertEqual(files, set(re.findall(r"\]\(\./([^)]+)\)", guide)))

    def test_references_lead_to_a_heading(self) -> None:
        checked = 0
        for path in EXAMPLES.rglob("*"):
            if path.suffix not in {".mind", ".ir", ".py"}:
                continue
            for chapter, anchor in REFERENCE.findall(path.read_text(encoding="utf-8")):
                target = ROOT / chapter
                self.assertTrue(target.is_file(), f"{path.name}: {chapter}")
                if anchor:
                    self.assertIn(anchor, anchors(target), f"{path.name}: {chapter}#{anchor}")
                checked += 1
        self.assertGreater(checked, 10)

    def test_no_old_form(self) -> None:
        for path in EXAMPLES.rglob("*.mind"):
            self.assertEqual(old_forms(path.read_text(encoding="utf-8")), [], path.name)

    def test_an_old_form_is_found(self) -> None:
        self.assertEqual(len(old_forms("import tensor::zeros;")), 1)
        self.assertEqual(len(old_forms("let s = sum(m, axes=[1]);")), 1)
        self.assertEqual(old_forms("// import tensor::zeros;\nimport std.vec;"), [])


if __name__ == "__main__":
    unittest.main()
