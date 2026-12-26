"""The two integer tests for each chip, with their expected values. Standard library only.
usage: reference.py            prints the expected SHA-256 values
       reference.py check NAME dot|matvec FILE   compares a result file (one word for each line) and ends with 0 (equal) or 1
"""
import hashlib
import struct
import sys

MASK = 0xFFFFFFFF
ROWS, COLUMNS = 256, 512


def signed16(value: int) -> int:
    value &= 0xFFFF
    return value - 0x10000 if value & 0x8000 else value


def dot() -> list[int]:
    products = [((0x80000000 + i * 0x9E3779B1) * (0xFFFFFFFF - i * 0x85EBCA77)) & MASK for i in range(1024)]
    return products + [sum(products) & MASK]


def matvec() -> list[int]:
    vector = [(0x80000000 + c * 0x9E3779B1) & MASK for c in range(COLUMNS)]
    return [sum(signed16(12345 + r * 40503 + c * 30011) * vector[c] for c in range(COLUMNS)) & MASK for r in range(ROWS)]


def digest(words: list[int]) -> str:
    """SHA-256 of the products or the row sums as little-endian words. The last word of the dot test, the sum, is compared by value."""
    words = words[:1024]
    return hashlib.sha256(struct.pack(f"<{len(words)}I", *words)).hexdigest()


TESTS = {"dot": dot, "matvec": matvec}

if __name__ == "__main__":
    if len(sys.argv) == 1:
        for name, test in TESTS.items():
            words = test()
            print(f"{name}: words {len(words)} last {words[-1]} sha256 {digest(words)}")
        sys.exit(0)
    _, _, label, name, path = sys.argv
    expected, words = TESTS[name](), [int(line) & MASK for line in open(path) if line.strip()]
    if len(words) != len(expected):
        sys.exit(f"{label} {name}: UNVERIFIED, {len(words)} words and not {len(expected)}")
    wrong = sum(x != y for x, y in zip(words, expected))
    print(f"{label} {name}: {'DIFFERENT' if wrong else 'EQUAL'} wrong {wrong} of {len(expected)} sha256 {digest(words)}")
    sys.exit(1 if wrong else 0)
