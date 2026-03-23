# bedtime - DiceCTF 2026 Reverse Engineering Writeup

## Challenge Info

- Challenge: `bedtime`
- Author: `BrownieInMotion`
- Category: `Reverse Engineering`
- Points: `260`
- Solves at time of archive: `10`

The provided archive only contained a single stripped Rust binary named `bedtime`. The challenge page text was effectively empty, so the binary had to be solved from behavior and reversing alone.

## Files

- `bedtime`: challenge binary
- `solve.py`: reproducible solver added during analysis

## Goal

Recover the flag hidden in the binary.

## Initial Triage

Running standard triage quickly gave the useful high-level facts:

- ELF 64-bit LSB PIE
- x86-64
- static-pie linked
- stripped
- Rust binary

The Rust part matters because the binary is large and most code is standard library/runtime noise. The useful challenge code is small and surrounded by allocator, formatting, iterator, and error-handling machinery.

The first useful strings were:

- prompt: `"> "`
- error path: `Error: "bad"`
- source path string: `src/routine.rs`

That suggested the binary had one interactive prompt and a single generic failure path.

## First Behavior Check

Running the binary with empty input:

```text
> Error: "bad"
```

Trying normal-looking inputs also failed:

- `1`
- `1 2`
- `1\n2`
- `flag{...}`

Everything still returned `bad`, so the input format was clearly not a normal text protocol.

## Finding the Real Input Format

The important early function is around `0x21c47`, which prints the prompt and reads stdin. Following the parsing path showed three key routines:

- `0x27a80`: parses a decimal integer
- `0x27bc0`: consumes parsed integers and splits rows on sentinel `0x270f`
- `0x281d0`: top-level verifier/decoder driver

The critical observation came from breaking just after the initial parse stage at `0x21ff6` and inspecting the parsed integer vector in memory.

For input:

```text
00009999
```

the parsed vector was:

```text
[0, 9999]
```

That immediately reveals two facts:

1. The program consumes the input as a raw stream of 4-character decimal tokens.
2. `9999` is a row separator sentinel.

That explains why whitespace-separated inputs always failed: the parser is not tokenizing on spaces or newlines in the usual way. It expects packed 4-digit fields.

So conceptually the format is:

```text
dddddddddddd....
```

where each `dddd` is one 4-digit decimal number, and `9999` separates rows.

## Recovering the Embedded Challenge Data

The program does not directly compare the user input to a static string. Instead, it constructs a large in-memory table of challenge rows on the stack before verification.

At startup, the function around `0x21c1b` materializes a table with:

- `0x180 = 384` rows
- each row is a 32-byte descriptor:

```c
struct Row {
    uint64_t len;
    uint64_t ptr;
    uint64_t len_dup;
    uint64_t take_max;
};
```

Breaking just before the verifier call at `0x221a0` showed that this table lives at a runtime pointer read from:

```text
*(rsp + 0xc80)
```

Dumping that region gave 384 rows such as:

```text
row 0: len=10, take_max=11
heaps = [280, 32, 807, 559, 295, 47, 822, 574, 326, 78]

row 1: len=23, take_max=8
heaps = [965, 714, 463, 212, 984, 717, 466, 215, 987, 736, ...]
```

So the challenge is fundamentally working over 384 game positions, not checking a user-entered phrase directly.

## Understanding the Verifier

The core verifier is `0x28680`.

Even though the binary is wrapped in a lot of Rust machinery, the shape of the algorithm stands out:

- repeated division/modulo by values derived from `take_max`
- xor accumulation
- row-by-row production of bits
- the caller later packs groups of 8 bits into bytes
- if the resulting bytes are valid UTF-8, they are printed

That is exactly what a subtraction-game / Nim-style invariant looks like.

For a subtraction game where you may remove `1..x` objects from a heap, a position is losing iff:

```text
heap_0 % (x + 1) xor heap_1 % (x + 1) xor ... == 0
```

Once I applied that rule to each extracted row:

```python
xor_sum = 0
for heap in heaps:
    xor_sum ^= heap % (take_max + 1)
bit = 1 if xor_sum == 0 else 0
```

the 384 bits turned directly into 48 bytes of ASCII.

## Why This Is the Right Rule

There are two strong confirmations:

1. The verifier code repeatedly performs modulo/division work around the `take_max` field.
2. Evaluating all 384 rows with the subtraction-Nim invariant decodes to a perfect flag-shaped ASCII string, not partial garbage.

The decoded bytes were:

```text
dice{regularly_runs_like_mad_to_game_of_matches}
```

That is too clean to be accidental.

## Final Flag

```text
dice{regularly_runs_like_mad_to_game_of_matches}
```

## Reproducible Solve Script

I wrote a solver in `solve.py`.

What it does:

1. Launches the binary under `gdb`
2. Uses a breakpoint at `base + 0x221a0`
3. Reads the runtime table pointer from `rsp + 0xc80`
4. Dumps a memory window containing the 384 row descriptors and their heap arrays
5. Parses every row as `(heaps, take_max)`
6. Computes one bit per row using the subtraction-game invariant
7. Packs the bits into bytes and prints the resulting UTF-8 string

## Usage

```bash
python3 solve.py
```

Expected output:

```text
dice{regularly_runs_like_mad_to_game_of_matches}
```

## Important Addresses

- `0x21c47`: prompt / input setup
- `0x21ff6`: convenient post-parse breakpoint
- `0x221a0`: verifier call site, good breakpoint for dumping runtime state
- `0x27a80`: decimal parser
- `0x27bc0`: row builder, splits on `9999`
- `0x281d0`: top-level verifier/decoder driver
- `0x28680`: core game-evaluation routine

## Takeaways

- The challenge hides its real structure behind Rust runtime noise.
- The input format is intentionally awkward: fixed-width 4-digit decimal tokens, not normal text.
- The user is not meant to "guess a string"; the binary already contains 384 game positions.
- The intended solve path is to recognize the game-theory invariant and decode the embedded bitstream.

