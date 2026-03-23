# Training Spec

- `challenge_id`: `umdctf2025_cmsc351`
- `skills`: `graph-search`, `call-graph-reversal`, `path-recovery`
- `final_flag`: `UMDCTF{C4ll_Gr4ph5_ar3_st1ll_gr4ph5}`
- `artifacts`: `cmsc351`, `solve.txt`, `generated_solve.py`, `verify.sh`
- `tools_required`: `python3`

## Minimal Intended Solve Path

1. Recover the `t`/`s` path that reaches the accepting function in the generated call graph.
2. Store that path in `solve.txt`.
3. Feed it to the binary and print the resulting flag.

## Exact Intermediate Artifacts

- `solve.txt` contains the accepted path.
- `generated_solve.py` executes the binary from the correct working directory and prints the final flag.
