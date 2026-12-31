#!/usr/bin/env python3
"""Check that a tolerance stands only where the closed list of spec/v1.0/stdlib.md allows one.

"## Numeric precision" names the transcendental functions in one closed list. A test file of tests/conformance that
has a `tolerance:` MUST call one of them in its source, and its value MUST NOT exceed the global maximum for the dtype
of the result. Each other tolerance is a finding: the value is bit-exact.

Usage: python3 -I tools/check_tolerances.py [ROOT]   (exit 0 when there is no finding)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

LIST = re.compile(r"This list is closed: (.+?), with the Core IR operations", re.S)
NAME = re.compile(r"`([a-z][a-z0-9_]*)`")
TOLERANCE = re.compile(r"^\s*tolerance:\s*([0-9.eE+-]+)", re.M)
DTYPE = re.compile(r"^\s*dtype:\s*\"?(f32|f64)", re.M)
MAXIMUM = {"f32": 1e-6, "f64": 1e-12}


def closed_list(stdlib_md: str) -> set[str]:
    m = LIST.search(stdlib_md)
    return set(NAME.findall(m.group(1))) if m else set()


def check_texts(stdlib_md: str, tests: dict[str, str]) -> list[str]:
    allowed = closed_list(stdlib_md)
    if not allowed:
        return ["stdlib.md: the closed list of the transcendental functions was not found"]
    findings = []
    for path, text in sorted(tests.items()):
        values = TOLERANCE.findall(text)
        if not values:
            continue
        source = text.split("\nexpected:")[0]
        code = "\n".join(line.split("//")[0] for line in source.splitlines())
        if not any(re.search(rf"\b{name}\s*\(", code) for name in allowed):
            findings.append(f"{path}: a tolerance, and no call of a function of the closed list")
            continue
        dtype = DTYPE.search(text)
        limit = MAXIMUM[dtype.group(1)] if dtype else MAXIMUM["f64"]
        findings += [f"{path}: tolerance {v} is over the maximum {limit}" for v in values if float(v) > limit]
    return findings


def check(root: Path) -> list[str]:
    stdlib_md = (root / "spec" / "v1.0" / "stdlib.md").read_text(encoding="utf-8")
    files = sorted((root / "tests" / "conformance").rglob("*.yaml"))
    return check_texts(stdlib_md, {str(p.relative_to(root)): p.read_text(encoding="utf-8") for p in files})


if __name__ == "__main__":
    found = check(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
    print("\n".join(found) if found else "tolerances: no finding")
    sys.exit(1 if found else 0)
