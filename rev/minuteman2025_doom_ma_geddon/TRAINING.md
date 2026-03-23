# Training Spec

- `challenge_id`: `minuteman2025_doom_ma_geddon`
- `skills`: `symbolic-execution`, `constraint-solving`, `angr`
- `final_flag`: `MINUTEMAN{y0ur3_4n_h0n0r4ry_t3chn0m4nc3r_0f65b177}`
- `artifacts`: `static/doomageddon`, `src/solve.py`, `generated_solve.py`, `verify.sh`
- `tools_required`: `python3`, `angr`

## Minimal Intended Solve Path

1. Recognize that the checker is a deterministic constraint system over a 50-byte input.
2. Model stdin symbolically and constrain bytes to printable ASCII.
3. Explore execution to the win address while avoiding the lose address.
4. Recover the satisfying stdin bytes as the flag.

## Exact Intermediate Artifacts

- `generated_solve.py` reaches the win address and prints the final flag.
- `verify.sh` checks both the provided `src/solve.py` and `generated_solve.py`.
