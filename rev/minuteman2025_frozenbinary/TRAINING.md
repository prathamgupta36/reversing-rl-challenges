# Training Spec

- `challenge_id`: `minuteman2025_frozenbinary`
- `skills`: `binary-patching`, `control-flow-fixup`
- `final_flag`: `MINUTEMAN{s3t_f1re_2_fr0zen_byt3s}`
- `artifacts`: `static/frozenbinary.zip`, `generated_solve.py`, `verify.sh`
- `tools_required`: `python3`

## Minimal Intended Solve Path

1. Extract the binary from `static/frozenbinary.zip`.
2. Locate the short jump that skips flag generation.
3. Patch `eb 05` to `90 90`.
4. Execute the patched binary and read the printed flag.

## Exact Intermediate Artifacts

- `generated_solve.py` extracts the binary if needed.
- `generated_solve.py` patches the jump and prints the final flag.
