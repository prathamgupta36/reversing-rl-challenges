# STM32470M1C Writeup

## Challenge Summary

The challenge ships a stripped ARM Cortex-M firmware image for an STM32 dev board. The description hints that the binary only blinks the console LED, and that the author relied on `no_std` plus optimizations to hide the logic.

The important implication is that this is not a normal userspace crackme. There is no friendly CLI output to inspect, no symbols, and no obvious runtime environment. The right approach is to treat it like embedded firmware:

- identify the architecture and execution model,
- find the input validation path,
- see what happens after validation succeeds,
- reconstruct the side channel used to leak the real flag.

The final flag is:

`ptm{c4N_y0u_S3e_tH3_l1gh7s_13b922b5b3dd862a}`


## 1. Initial Triage

### What I did

I started with ordinary static triage:

```bash
file prototype
readelf -hS -l prototype
rabin2 -I prototype
rabin2 -zz prototype
```

This showed:

- `prototype` is a `32-bit LSB ARM ELF`, statically linked, stripped.
- The memory layout is MCU-style, with flash around `0x08000000` and RAM around `0x20000000`.
- Useful strings exist even though symbols do not.

The two most useful strings were:

- `Failed to parse UUID string`
- `Invalid UUID`

### Why I did it

On stripped firmware, strings are often the fastest way to find the user-controlled gate. If the binary mentions UUID parsing and invalid input, that is almost certainly a front door into the challenge logic.


## 2. Getting Usable Disassembly

### What I did

Standard disassembly was noisy until I forced Thumb/Cortex settings in `r2`:

```bash
r2 -q -e scr.color=false -e asm.cpu=cortex -e asm.bits=16 prototype
```

Once Thumb mode was correct, I followed the UUID-related path into the handler around `0x0800fd62`.

### Why I did it

This firmware is built for a Cortex-M target, so Thumb decoding matters. Without that, control flow and function boundaries are misleading, especially in optimized Rust firmware.


## 3. Reversing the UUID Gate

### What I did

I isolated two small routines that completely define the first gate:

- `0x080100ca`: UUID-like parser
- `0x080100be` -> `0x08012bf8`: validator

#### Parser at `0x080100ca`

The parser:

- requires an input length of exactly `36`,
- skips `-`,
- accepts only hex digits,
- packs exactly `32` nibbles into `16` bytes,
- fails if any character is invalid or if the nibble count is wrong.

This is not a true UUID parser in the library sense. It only expects UUID formatting.

#### Validator at `0x08012bf8`

The validator checks two things:

1. A CRC over bytes `0..13`.
2. An XOR/table predicate over all `16` bytes.

The CRC is:

- init: `0x1d0f`
- poly: `0x1021`
- stored in bytes `14..15` in little-endian form

After that, the input is XORed against the static key at `0x08013c18`:

```text
65 57 6d 9f 83 37 19 43 ae 10 cf 8d b0 79 0f 24
```

Then the low nibble of the first XORed byte indexes a 16-entry pair table at `0x08013c28`. The two selected positions must both equal `0x41` after XOR.

I reimplemented all of this in:

- `artifacts/solve_uuid.py`

That script deterministically builds one valid UUID:

`65576dde-8337-1943-ae10-cf8df1795c74`

### Why I did it

At this point I needed to answer a basic question: is the UUID itself the flag, or just a gate?

Reimplementing the validator made that answer obvious. The check is underconstrained, so there are many valid UUIDs. That means the UUID is not the final challenge output. It is only an unlock token.


## 4. Following the Success Path

### What I did

After a valid UUID, the code path at `0x0800ff98` does not print a flag. Instead it updates task state and installs a callback:

- it initializes state around `[fp+0x70]`,
- sets a function pointer near `0x08010171`,
- marks the object as active,
- returns into an async/task-driven control flow.

The important function after that is the large state machine at:

- `0x08000510`

### Why I did it

The challenge explicitly says the binary only blinks the LED. Once I knew the UUID was only a gate, the only reasonable next step was to inspect the LED logic, because that is where the real output had to be hiding.


## 5. Reversing the LED State Machine

### What I did

`0x08000510` is a huge compiler-lowered switch over a state number. The cases all follow the same pattern:

1. wait for the previous deadline,
2. update GPIO state,
3. set a new deadline,
4. store the next state.

The recurring delays are:

- `0x1b`
- `0x35`
- `0x4f`

And the GPIO writes alternate between:

- LED on,
- LED off,
- longer gap.

That is exactly the shape of a signaling alphabet, not a normal status blink.

I reduced the state machine to simple triples of:

- action: `on` / `off` / `gap`
- delay
- next state

### Why I did it

Trying to understand the whole function as raw disassembly is a waste of time. The important semantic content is not the register churn, it is the emitted timing pattern. Once I recognized that, the right move was to normalize the switch into an abstract blink stream.


## 6. Dealing With Analysis Artifacts

### What I did

There were two annoying issues:

1. `r2`'s decompiler view skipped periodic cases:
   - `61, 121, 181, 241, 301, 361, 421, 481`
2. The state machine continues linearly past labeled case `511`.

To fix that, I did two things:

- for the missing periodic cases, I dumped the exact addresses directly with `pd`;
- for the tail after `511`, I disassembled the raw linear region starting at `0x0800d3c0` and extracted the remaining state transitions manually.

That produced a complete state sequence through state `570`.

### Why I did it

The blink stream was almost decodable before this, but a few dropped cases corrupted the message. Because the corruption was periodic, it was clearly a tooling problem rather than firmware logic. Fixing the extraction was necessary before trusting any decoded payload.


## 7. Morse Decode

### What I did

The normalized timing units decode cleanly as Morse-like symbols:

- `0x1b` on = dot
- `0x4f` on = dash
- `0x35` extra gap = letter boundary

Decoding all complete letter groups produced this string:

`OB2G263DGRHF66JQOVPVGM3FL52EQM27NQYWO2BXONPTCM3CHEZDEYRVMIZWIZBYGYZGC`

### Why I did it

A direct Morse decode into readable English would have been nice, but instead the output alphabet was:

- uppercase letters `A-Z`
- digits `2-7`

That is a strong signature of Base32.


## 8. Base32 Decode

### What I did

I Base32-decoded the recovered payload and got:

`ptm{c4N_y0u_S3e_tH3_l1gh7s_13b922b5b3dd862a`

This is obviously almost the flag:

- it has the expected `ptm{...` prefix,
- it is meaningful leetspeak English,
- it only lacks the closing brace.

I then re-encoded the completed candidate and got:

`OB2G263DGRHF66JQOVPVGM3FL52EQM27NQYWO2BXONPTCM3CHEZDEYRVMIZWIZBYGYZGC7I`

The firmware had only transmitted the prefix through `...YZGC`. The next Base32 character should have been `7`.

The last observed LED symbol prefix was:

`--.`

That is the beginning of Morse `7`, which is:

`--...`

So the firmware was cut off while emitting the last symbol. That explains why the Base32 stream is one character short and why the decoded text is missing only the final `}`.

I encoded this reconstruction logic in:

- `artifacts/recover_flag.py`

### Why I did it

I did not want to guess the closing brace purely from convention. Re-encoding the completed candidate and matching it against the observed partial Morse prefix made the final step evidence-backed rather than hand-wavy.


## 9. Final Solution

### Valid UUID gate

One valid UUID that passes the firmware check is:

`65576dde-8337-1943-ae10-cf8df1795c74`

### Real flag

`ptm{c4N_y0u_S3e_tH3_l1gh7s_13b922b5b3dd862a}`


## 10. Reproduction

### UUID solver

```bash
python artifacts/solve_uuid.py
```

This prints a valid UUID for the first gate.

### Flag reconstruction

```bash
python artifacts/recover_flag.py
```

This prints the final flag.


## 11. Takeaways

- The UUID check is intentionally a decoy gate, not the actual flag.
- The real exfiltration channel is the LED timing state machine.
- Optimized `no_std` firmware is still very reversible if you reduce it to dataflow and emitted behavior.
- When a decoded message almost works but has periodic corruption, suspect the analysis tooling before suspecting the target.
