#!/usr/bin/env python3

from pathlib import Path


ROOT = Path(__file__).resolve().parent
BIN = ROOT / "simple-crackme" / "simple-crackme"
OUT = ROOT / "simple-crackme" / "hidden.bin"
START = 0x15D0
SIZE = 0x210


def main() -> None:
    data = BIN.read_bytes()
    OUT.write_bytes(data[START : START + SIZE])
    print(f"offset=0x{START:x}")
    print(f"size=0x{SIZE:x}")
    print(f"output={OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
