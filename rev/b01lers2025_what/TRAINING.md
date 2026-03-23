# Training Spec

- `challenge_id`: `b01lers2025_what`
- `skills`: `vm`, `bytecode-reversal`, `inverse-execution`
- `final_flag`: `bctf{1m_p3rplexed_to_s4y_th3_v3ry_l34st_rzr664k1p5v2qe4qdkym}`
- `artifacts`: `dist/what`, `src/what.c`, `generated_solve.py`, `verify.sh`
- `tools_required`: `python3`

## Minimal Intended Solve Path

1. Recover the key schedule and opcode semantics for `W`, `H`, and `A`.
2. Split the program on `?`/`T` boundaries into one check per character.
3. Invert each segment while tracking the rolling key index across the whole program.
4. Reassemble the characters into the final flag.

## Exact Intermediate Artifacts

- `generated_solve.py` prints the fully reconstructed flag.
