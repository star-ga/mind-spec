import unittest
from pathlib import Path

from tools.check_tolerances import check, check_texts, closed_list

ROOT = Path(__file__).resolve().parent.parent.parent

STDLIB = "This list is closed: `exp`, `sin` and `softmax`, with the Core IR operations of the same names."


def case(call: str, tolerance: str = "1e-6", dtype: str = "f32") -> str:
    return f"input:\n  source: |\n    fn f() {{ {call} }}\nexpected:\n  output:\n    dtype: {dtype}\n    tolerance: {tolerance}\n"


class TestTolerances(unittest.TestCase):
    def test_repository_is_clean(self) -> None:
        self.assertEqual(check(ROOT), [])

    def test_repository_list_is_read(self) -> None:
        names = closed_list((ROOT / "spec" / "v1.0" / "stdlib.md").read_text(encoding="utf-8"))
        self.assertEqual(len(names), 17)  # positive control: the list was read whole
        self.assertIn("atan2", names)
        self.assertNotIn("sqrt", names)

    def test_listed_function_may_have_one(self) -> None:
        self.assertEqual(check_texts(STDLIB, {"a.yaml": case("exp(x)")}), [])

    def test_other_function_is_found(self) -> None:
        for call in ("sum(x, [], false)", "matmul(a, b)", "expand(x)", "y // exp(x)"):
            self.assertEqual(len(check_texts(STDLIB, {"a.yaml": case(call)})), 1, call)

    def test_value_over_the_maximum_is_found(self) -> None:
        self.assertEqual(len(check_texts(STDLIB, {"a.yaml": case("sin(x)", "1e-5")})), 1)
        self.assertEqual(len(check_texts(STDLIB, {"a.yaml": case("sin(x)", "1e-6", "f64")})), 1)

    def test_missing_list_is_found(self) -> None:
        self.assertEqual(len(check_texts("no list", {"a.yaml": case("exp(x)")})), 1)


if __name__ == "__main__":
    unittest.main()
