# challenge7 Writeup

## Summary

The challenge binary is a stripped 64-bit PIE ELF that asks for a flag and prints either `bad` or `correct`.

The important part is that it does **not** validate the input directly in its static `.text` section. Instead, it:

1. Performs a few environment/self-checks.
2. Computes a context value from its own `.text` section.
3. Uses a table-driven VM to build a RWX memory region at runtime.
4. Executes generated code inside that region.
5. Patches that region once more after each generated-code stage.
6. Hashes the final region and compares it to an embedded digest.

The flag is:

```text
gigem{this_will_be_the_flag_for_challenge_7}
```

## Initial Triage

After extracting `challenge7.tar.gz`, the binary is:

```text
ELF 64-bit LSB pie executable, x86-64, stripped
```

Running it shows a simple interface:

```text
flag> bad
```

Strings immediately expose the first useful landmarks:

- `flag> `
- `correct`
- `bad`
- `/proc/self/status`
- `TracerPid:`
- `LD_PRELOAD`
- `/proc/self/exe`
- `.text`

That strongly suggests:

- anti-debug / anti-hooking checks,
- some kind of self-inspection,
- and a validator hidden behind runtime-generated code.

## What `main` Does

The main function is large, but its high-level flow is manageable.

### 1. Parse `/proc/self/exe`

The program opens its own on-disk ELF image and reads section/program data from it. It walks section headers until it finds the `.text` section.

For PIE binaries, it also uses `dl_iterate_phdr` to recover the relocated in-memory base.

### 2. Build an environment-dependent context

The helper at `0x32d0`:

- hashes the program’s `.text` section with SHA-256,
- checks `/proc/self/status` for `TracerPid`,
- checks `LD_PRELOAD`,
- combines those values with embedded constants,
- and writes a 32-byte context block.

In a clean environment, this context becomes stable and the rest of the VM can proceed normally.

### 3. Start a VM / code builder

The binary allocates an RWX mapping of size `0x1f60`.

It then uses:

- a blob table in `.data.rel.ro` at `0x11600`,
- a large state table in `.rodata` at `0x4240`,
- and a SHA-256-based state transition rule

to grow and patch bytes into the RWX buffer.

Each VM entry is 0x34 bytes:

- 32-byte SHA-256 tag
- 1-byte opcode
- four 32-bit operands

The current state is:

```text
sha256(current_region || state_word || ctx)
```

and that digest selects the next VM entry.

## VM Semantics

The VM uses five meaningful operations in practice:

- `op 0`: prepend bytes from a decoded blob
- `op 1`: append bytes from a decoded blob
- `op 2`: patch existing bytes in place
- `op 3`: delete bytes
- `op 4`: call generated code and update the VM state
- `op 5`: terminate and perform the final digest check

The decoded bytes are not stored plainly in the binary. They are pulled from blob slices and XORed with the 32-byte context derived earlier.

So the program is effectively using:

- self-hash,
- environment checks,
- and a table-driven builder

to synthesize its real validator only at runtime.

## The Key Observation

The first `op 4` happens after the VM has built a region of length `0x290`. That region starts with valid x86-64 code and can be disassembled independently.

Dumping that generated region shows the first generated function is the actual flag checker.

More specifically:

- it expects a flag of length `44`,
- it checks the fixed prefix `gigem{`,
- it checks the fixed suffix `}`,
- and then it validates the 37 middle characters one by one.

That last part is the break in the challenge: the generated checker is **incremental**. A correct character advances the internal loop cleanly, and a wrong character contaminates `ebp` and causes failure.

That means we do **not** need to symbolically solve the entire checker at once.

## Solving Strategy

I used a two-stage approach.

### Stage 1: Rebuild the generated checker

The solver reconstructs the VM exactly enough to reach the first generated-code call:

- parse the blob table from `0x11600`,
- parse the VM table from `0x4240`,
- derive the 32-byte context from `.text`,
- seed the initial byte from position `0xc5`,
- repeatedly apply VM operations until the first `op 4`.

At that point, the generated checker region is available as raw machine code.

### Stage 2: Emulate the checker one character at a time

Instead of manually rewriting the checker in Python, I used Unicorn to emulate the generated x86-64 code directly.

The recovery method is:

1. Prepare input as `gigem{` + 37 unknown chars + `}`.
2. Run the generated checker until the top of its per-character loop.
3. Save the emulator context.
4. For each position:
   - try every allowed character `[0-9a-z_]`,
   - run exactly one checker iteration,
   - keep the character that leaves the checker in the good state,
   - restore the saved state and continue.

This works because for each position there is exactly one candidate that preserves the success path.

Recovered body:

```text
this_will_be_the_flag_for_challenge_7
```

Final flag:

```text
gigem{this_will_be_the_flag_for_challenge_7}
```

## Why This Works

The checker’s loop is deterministic and local:

- it consumes one middle character at a time,
- updates a few rolling registers,
- and sets a failure accumulator if the character is wrong.

Because the code is generated before execution and then remains stable for the checker phase, emulating it directly is simpler and safer than reimplementing every arithmetic detail by hand.

## Verification

The recovered flag validates against the original binary:

```text
$ printf 'gigem{this_will_be_the_flag_for_challenge_7}\n' | ./work/challenge7/challenge7
flag> correct
```

The included solver also reproduces the flag:

```text
$ python3 solve.py
gigem{this_will_be_the_flag_for_challenge_7}
```

## Files

- `solve.py`: reconstructs the generated checker and recovers the flag body with Unicorn.

