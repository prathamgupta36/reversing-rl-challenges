# Training Spec

- `challenge_id`: `lactf2026_thefish`
- `skills`: `esolang-lifting`, `custom-encoding`, `collatz-parity-reversal`
- `final_flag`: `lactf{7h3r3_m4y_83_50m3_155u35_w17h_7h15_1f_7h3_c011472_c0nj3c7ur3_15_d15pr0v3n}`
- `artifacts`: `fish.py`, `solve.py`
- `tools_required`: `python3`

## Minimal Intended Solve Path

1. Recognize that the program folds the input bytes into a big-endian integer.
2. Recognize that it encodes the parity bits of a Collatz-style process into one huge accumulator.
3. Extract the hardcoded accumulator constant from `fish.py`.
4. Reverse the parity encoding to recover the original integer and decode it as ASCII bytes.

## Exact Intermediate Artifacts

- `solve.py` extracts the accumulator constant directly from `fish.py`.
- `solve.py` prints `acc_bits=<count>` to prove the parity stream was reconstructed.
- `solve.py` prints the decoded ASCII flag.

## Command-Level Evidence

```bash
python3 solve.py
```

Expected stdout contains:

```text
acc_bits=...
lactf{...}
```

## Alternate Valid Paths

- The accumulator can be extracted by reading the `n` instruction directly from `fish.py` or by instrumenting the interpreter.
- The reverse process can be implemented symbolically or directly from the parity-bit recurrence.

## Failure Modes

- Reversing the parity bits in forward order gives the wrong integer.
- Decoding the integer as little-endian bytes produces garbage.
