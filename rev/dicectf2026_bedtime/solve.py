#!/usr/bin/env python3

import re
import struct
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BIN = ROOT / "bedtime"
ROW_COUNT = 384
TABLE_DUMP_OFF = 0x1E000
TAIL_DUMP_SIZE = 0x4000
BREAK_OFF = 0x221A0
ENTRY_OFF = 0xA847


def dump_runtime_table() -> tuple[int, bytes]:
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        inp = tmp / "input.txt"
        gdb_script = tmp / "dump.gdb"
        mem = tmp / "mem.bin"

        inp.write_text("00009999", encoding="ascii")
        gdb_script.write_text(
            "\n".join(
                [
                    "set pagination off",
                    "set confirm off",
                    f"starti < {inp}",
                    f"set $base = $pc - {ENTRY_OFF:#x}",
                    f"b *($base + {BREAK_OFF:#x})",
                    "c",
                    "set $tbl = *(unsigned long*)($rsp+0xc80)",
                    f"set $start = $tbl - {TABLE_DUMP_OFF:#x}",
                    f"set $end = $tbl + {TAIL_DUMP_SIZE:#x}",
                    'printf "tbl=%p\\n", $tbl',
                    f"dump binary memory {mem} $start $end",
                    "quit",
                ]
            ),
            encoding="ascii",
        )

        proc = subprocess.run(
            ["gdb", "-q", str(BIN), "-x", str(gdb_script)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )

        match = re.search(r"tbl=(0x[0-9a-fA-F]+)", proc.stdout)
        if not match:
            raise RuntimeError("failed to locate runtime table pointer")

        tbl = int(match.group(1), 16)
        return tbl, mem.read_bytes()


def parse_rows(tbl: int, dump: bytes) -> list[tuple[list[int], int]]:
    base = tbl - TABLE_DUMP_OFF
    table_off = TABLE_DUMP_OFF
    rows: list[tuple[list[int], int]] = []

    for i in range(ROW_COUNT):
        off = table_off + i * 32
        length, ptr, length2, take_max = struct.unpack_from("<QQQQ", dump, off)
        if length != length2:
            raise ValueError(f"row {i} length mismatch")
        vals_off = ptr - base
        vals = list(struct.unpack_from(f"<{length}Q", dump, vals_off)) if length else []
        rows.append((vals, take_max))

    return rows


def decode_flag(rows: list[tuple[list[int], int]]) -> bytes:
    bits = []
    for heaps, take_max in rows:
        xor_sum = 0
        mod = take_max + 1
        for heap in heaps:
            xor_sum ^= heap % mod
        bits.append(1 if xor_sum == 0 else 0)

    out = bytearray()
    for i in range(0, len(bits), 8):
        value = 0
        for bit in bits[i : i + 8]:
            value = (value << 1) | bit
        out.append(value)
    return bytes(out)


def main() -> None:
    tbl, dump = dump_runtime_table()
    rows = parse_rows(tbl, dump)
    flag = decode_flag(rows)
    print(flag.decode("utf-8"))


if __name__ == "__main__":
    main()
