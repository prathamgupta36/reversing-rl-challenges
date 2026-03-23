# Training Spec

- `challenge_id`: `uoftctf2025_highly_optimized`
- `skills`: `vm`, `bytecode-analysis`, `algebraic-simplification`
- `final_flag`: `uoftctf{vmr00m_vmr00m}`
- `artifacts`: `dist/highly-optimized`, `generated_solve.py`, `verify.sh`
- `tools_required`: `python3`

## Minimal Intended Solve Path

1. Recover the VM bytecode layout.
2. Recognize that each character loop implements repeated subtraction.
3. Replace the slow loop with the equivalent modulo operation.
4. Compute one character per 12-word bytecode block.

## Exact Intermediate Artifacts

- `generated_solve.py` reconstructs the flag directly from bytecode constants.
