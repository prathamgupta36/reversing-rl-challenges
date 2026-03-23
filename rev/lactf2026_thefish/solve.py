#!/usr/bin/env python3

from pathlib import Path
import re


SOURCE = Path(__file__).with_name("fish.py")
ACC_PATTERN = re.compile(r"if n == (\d+):")


def extract_acc(source: Path) -> int:
    match = ACC_PATTERN.search(source.read_text(encoding="utf-8"))
    if not match:
        raise ValueError("failed to locate accumulator constant in fish.py")
    return int(match.group(1))


def reverse_acc(acc: int) -> tuple[int, int]:
    bits = bin(acc)[2:]
    parity_bits = bits[1:]
    n = 1
    for bit in reversed(parity_bits):
        if bit == "0":
            n *= 2
            continue
        prev = 2 * n - 1
        if prev % 3 != 0:
            raise ValueError("invalid reversed Collatz state")
        n = prev // 3
    return n, len(parity_bits)


def main() -> None:
    acc = extract_acc(SOURCE)
    value, nbits = reverse_acc(acc)
    flag = value.to_bytes((value.bit_length() + 7) // 8, "big").decode("ascii")
    print(f"acc_bits={nbits}")
    print(flag)


if __name__ == "__main__":
    main()
