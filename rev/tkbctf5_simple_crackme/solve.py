#!/usr/bin/env python3

import zlib

try:
    from z3 import BitVec, BitVecVal, Or, Solver, sat
except ImportError as exc:
    raise SystemExit("requires z3-solver (`pip install z3-solver`)") from exc


KEY = 0x017F017F017F017F
CRC_TARGET = 0xC758A8AC
P = [1, 2, 3, 5, 7, 11, 13, 17]
ENC_TARGETS = [
    0x8900970067058709,
    0x07DC2CCC8BAD4997,
    0xCF63D5380C3D6C03,
    0xF893F11A1EB1C6AD,
    0x8CDA2DF4859A6A77,
    0xF2DC0AC7E0B7E32B,
    0xC82C335CA65E60F5,
    0x43DF3465E0021399,
]
TARGETS = [value ^ KEY for value in ENC_TARGETS]


def solve_flag() -> tuple[str, list[int]]:
    words = [BitVec(f"q{i}", 64) for i in range(4)]
    solver = Solver()

    for p, y in zip(P, TARGETS):
        p64 = BitVecVal(p, 64)
        expr = words[0] + p64 * words[1] + p64 * p64 * words[2] + p64 * p64 * p64 * words[3]
        solver.add(expr == BitVecVal(y, 64))

    while solver.check() == sat:
        model = solver.model()
        values = [model[word].as_long() for word in words]
        candidate = b"".join(value.to_bytes(8, "little") for value in values)
        if (zlib.crc32(candidate) & 0xFFFFFFFF) == CRC_TARGET:
            return candidate.decode("ascii"), values
        solver.add(Or(*[word != model[word] for word in words]))

    raise RuntimeError("no valid flag candidate found")


def main() -> None:
    flag, values = solve_flag()
    for index, value in enumerate(values):
        print(f"q{index}=0x{value:016x}")
    print(flag)


if __name__ == "__main__":
    main()
