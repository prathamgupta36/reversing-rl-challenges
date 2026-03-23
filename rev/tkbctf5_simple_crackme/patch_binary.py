#!/usr/bin/env python3

from pathlib import Path
import struct


ROOT = Path(__file__).resolve().parent
BIN = ROOT / "simple-crackme" / "simple-crackme"
OUT = ROOT / "simple-crackme" / "simple-crackme.patched"


def main() -> None:
    data = bytearray(BIN.read_bytes())
    phoff = 0x40 + 3 * 56
    ptype, flags, off, vaddr, paddr, filesz, memsz, align = struct.unpack_from(
        "<IIQQQQQQ", data, phoff
    )

    if (ptype, flags, off, filesz, memsz) != (1, 5, 0x1000, 0x5D0, 0x5D0):
        raise ValueError("unexpected program header layout")

    struct.pack_into(
        "<IIQQQQQQ",
        data,
        phoff,
        ptype,
        flags,
        off,
        vaddr,
        paddr,
        0x820,
        0x820,
        align,
    )

    OUT.write_bytes(data)
    OUT.chmod(0o755)
    print(f"output={OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
