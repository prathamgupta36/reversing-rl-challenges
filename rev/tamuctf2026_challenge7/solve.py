#!/usr/bin/env python3

from __future__ import annotations

import ctypes
import hashlib
import mmap
import struct
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_64
from unicorn.x86_const import (
    UC_X86_REG_EBP,
    UC_X86_REG_RCX,
    UC_X86_REG_RDI,
    UC_X86_REG_RDX,
    UC_X86_REG_RSI,
    UC_X86_REG_RSP,
)


BINARY_PATH = Path("work/challenge7/challenge7")

TEXT_OFF = 0x2180
TEXT_SIZE = 0x1630
CTX_CONST_OFF = 0x106E0

BLOB_TABLE_OFF = 0x11600
BLOB_TABLE_COUNT = 125

VM_TABLE_OFF = 0x4240
VM_ENTRY_COUNT = 0x3B8
VM_ENTRY_SIZE = 0x34

INITIAL_POS = 0xC5
INITIAL_START = 0xFB0
INITIAL_LEN = 1
MAP_SIZE = 0x1F60

CHECKER_ENTRY = 0x70
CHECKER_EXIT = 0x173


def load_binary(path: Path) -> bytes:
    return path.read_bytes()


def parse_blob_entries(binary: bytes):
    return [
        struct.unpack_from("<IIQ", binary, BLOB_TABLE_OFF + i * 16)
        for i in range(BLOB_TABLE_COUNT)
    ]


def parse_vm_entries(binary: bytes):
    entries = []
    for i in range(VM_ENTRY_COUNT):
        off = VM_TABLE_OFF + i * VM_ENTRY_SIZE
        tag = binary[off : off + 32]
        op = binary[off + 32]
        a, b, c, d = struct.unpack_from("<IIII", binary, off + 36)
        entries.append((tag, op, a, b, c, d))
    return entries


def build_ctx(binary: bytes) -> bytes:
    text_hash = hashlib.sha256(binary[TEXT_OFF : TEXT_OFF + TEXT_SIZE]).digest()
    const = binary[CTX_CONST_OFF : CTX_CONST_OFF + 32]
    return bytes(a ^ b for a, b in zip(const, text_hash))


def blob_bytes(binary: bytes, blob_entries, blob_idx: int, off: int, size: int, ctx: bytes) -> bytes:
    _, blob_len, ptr = blob_entries[blob_idx]
    if off > blob_len or blob_len - off < size:
        raise ValueError(f"invalid blob slice idx={blob_idx} off={off} size={size}")
    return bytes(binary[ptr + off + i] ^ ctx[(off + i) & 31] for i in range(size))


def initial_byte(binary: bytes, blob_entries, ctx: bytes) -> int:
    for start, length, ptr in blob_entries:
        if start <= INITIAL_POS < start + length:
            idx = INITIAL_POS - start
            return binary[ptr + idx] ^ ctx[idx & 31]
    raise ValueError("failed to locate initial byte")


def build_checker_region(binary: bytes) -> bytes:
    blob_entries = parse_blob_entries(binary)
    vm_entries = parse_vm_entries(binary)
    tag_to_entry = {tag: (op, a, b, c, d) for tag, op, a, b, c, d in vm_entries}

    ctx = build_ctx(binary)
    mem = bytearray(MAP_SIZE)
    mem[INITIAL_START] = initial_byte(binary, blob_entries, ctx)

    start = INITIAL_START
    length = INITIAL_LEN
    state = 0

    while True:
        tag = hashlib.sha256(mem[start : start + length] + struct.pack("<I", state) + ctx).digest()
        op, a, b, c, d = tag_to_entry[tag]

        if op == 4:
            return bytes(mem[start : start + length])
        if op == 0:
            start -= b
            mem[start : start + b] = blob_bytes(binary, blob_entries, d, a, b, ctx)
            length += b
            continue
        if op == 1:
            mem[start + length : start + length + b] = blob_bytes(binary, blob_entries, d, a, b, ctx)
            length += b
            continue
        if op == 2:
            mem[start + a : start + a + b] = blob_bytes(binary, blob_entries, d, c, b, ctx)
            continue
        if op == 3:
            mem[start + a : start + length - b] = mem[start + a + b : start + length]
            length -= b
            continue
        raise ValueError(f"unexpected opcode before checker: {op}")


def recover_flag_body(checker_region: bytes) -> str:
    code_addr = 0x100000
    input_addr = 0x200000
    out_addr = 0x300000
    stack_addr = 0x400000
    stack_size = 0x20000
    allowed = (b"0123456789" + b"abcdefghijklmnopqrstuvwxyz" + b"_")

    uc = Uc(UC_ARCH_X86, UC_MODE_64)
    for base, size in (
        (code_addr, 0x2000),
        (input_addr, 0x2000),
        (out_addr, 0x2000),
        (stack_addr, stack_size),
    ):
        uc.mem_map(base, size)

    uc.mem_write(code_addr, checker_region)
    uc.mem_write(input_addr, b"gigem{" + b"?" * 37 + b"}\0")
    uc.mem_write(out_addr, b"\0" * 0x100)

    uc.reg_write(UC_X86_REG_RSP, stack_addr + stack_size - 0x100)
    uc.reg_write(UC_X86_REG_RDI, input_addr)
    uc.reg_write(UC_X86_REG_RSI, 44)
    uc.reg_write(UC_X86_REG_RDX, 0x1337C0DE)
    uc.reg_write(UC_X86_REG_RCX, out_addr)

    first_loop = uc.hook_add(
        UC_HOOK_CODE,
        lambda emu, addr, size, _: emu.emu_stop() if addr == code_addr + CHECKER_ENTRY else None,
    )
    uc.emu_start(code_addr, code_addr + len(checker_region))
    uc.hook_del(first_loop)

    ctx = uc.context_save()
    recovered = []

    for idx in range(37):
        matches = []
        for ch in allowed:
            uc.context_restore(ctx)
            uc.mem_write(input_addr + 6 + idx, bytes([ch]))

            stop = {"addr": None}

            def one_step(emu, addr, size, user):
                if addr == code_addr + CHECKER_ENTRY and emu.reg_read(UC_X86_REG_RDI) != idx:
                    user["addr"] = addr
                    emu.emu_stop()
                elif addr == code_addr + CHECKER_EXIT:
                    user["addr"] = addr
                    emu.emu_stop()

            hook = uc.hook_add(UC_HOOK_CODE, one_step, stop)
            uc.emu_start(code_addr + CHECKER_ENTRY, code_addr + len(checker_region))
            uc.hook_del(hook)

            ebp = uc.reg_read(UC_X86_REG_EBP)
            next_idx = uc.reg_read(UC_X86_REG_RDI)
            good_mid = idx < 36 and stop["addr"] == code_addr + CHECKER_ENTRY and next_idx == idx + 1
            good_last = idx == 36 and stop["addr"] == code_addr + CHECKER_EXIT

            if ebp == 0 and (good_mid or good_last):
                matches.append((ch, uc.context_save()))

        if len(matches) != 1:
            raise RuntimeError(f"expected exactly one candidate at position {idx}, got {len(matches)}")

        ch, ctx = matches[0]
        recovered.append(chr(ch))
        uc.mem_write(input_addr + 6 + idx, bytes([ch]))

    return "".join(recovered)


def checker_accepts(checker_region: bytes, candidate: str) -> bool:
    size = (len(checker_region) + mmap.PAGESIZE - 1) & ~(mmap.PAGESIZE - 1)
    exec_mem = mmap.mmap(-1, size, prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
    exec_mem.write(checker_region)
    addr = ctypes.addressof(ctypes.c_char.from_buffer(exec_mem))
    func = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_void_p)(addr)
    out = (ctypes.c_uint32 * 8)()
    return bool(func(candidate.encode(), len(candidate), 0x1337C0DE, ctypes.cast(out, ctypes.c_void_p)))


def main() -> None:
    binary = load_binary(BINARY_PATH)
    checker_region = build_checker_region(binary)
    body = recover_flag_body(checker_region)
    flag = f"gigem{{{body}}}"

    if not checker_accepts(checker_region, flag):
        raise SystemExit("recovered flag failed checker verification")

    print(flag)


if __name__ == "__main__":
    main()
