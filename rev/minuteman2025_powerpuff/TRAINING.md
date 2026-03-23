# Training Spec

- `challenge_id`: `minuteman2025_powerpuff`
- `skills`: `xor-decode`, `constant-extraction`
- `final_flag`: `MINUTEMAN{Rowdyruff}`
- `artifacts`: `static/challenge`, `src.c`, `generated_solve.py`, `verify.sh`
- `tools_required`: `python3`

## Minimal Intended Solve Path

1. Recover the embedded encoded byte array.
2. Recognize the XOR key `0x3e`.
3. Decode the bytes and wrap the result in the challenge flag format.

## Exact Intermediate Artifacts

- `generated_solve.py` prints the decoded suffix and full final flag.
