# Training Spec

- `challenge_id`: `lactf2026_lactf1986`
- `skills`: `prng`, `lfsr`, `stream-reconstruction`, `fixed-point-bruteforce`
- `final_flag`: `lactf{3asy_3nough_7o_8rute_f0rce_bu7_n0t_ea5y_en0ugh_jus7_t0_brut3_forc3}`
- `artifacts`: `CHALL.IMG`, `CHALL.EXE`, `disasm.txt`, `solve.py`
- `tools_required`: `python3`

## Minimal Intended Solve Path

1. Identify that the checker uses a 20-bit hash of the input as the LFSR seed.
2. Reconstruct the 20-bit LFSR transition and the 73-byte XOR table.
3. Brute-force the `2^20` seed space while enforcing the known prefix `lactf{`.
4. Accept the candidate whose hash matches the seed.

## Exact Intermediate Artifacts

- `solve.py` prints a `seed=0x...` line for the accepted 20-bit seed.
- `solve.py` prints a 73-byte ASCII candidate starting with `lactf{`.

## Command-Level Evidence

```bash
python3 solve.py
```

Expected stdout contains:

```text
seed=0x...
lactf{...}
```

## Alternate Valid Paths

- The XOR table can be lifted from `disasm.txt` instead of directly from the executable.
- The search can be implemented in Python, C, or another fast local language; the reward should key on the recovered seed and final flag, not the language.

## Failure Modes

- Treating the state as wider than 20 bits produces the wrong keystream.
- Forgetting that the LFSR steps before each output byte shifts the entire candidate.
