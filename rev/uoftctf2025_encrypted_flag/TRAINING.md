# Training Spec

- `challenge_id`: `uoftctf2025_encrypted_flag`
- `skills`: `crypto-reversal`, `state-recovery`, `custom-aes-analysis`
- `final_flag`: `uoftctf{175_ju57_435_bu7_w0r53}`
- `artifacts`: `dist/enc_flag.zip`, `solve/aes.py`, `generated_solve.py`, `verify.sh`
- `tools_required`: `python3`

## Minimal Intended Solve Path

1. Extract `flag.enc` from `dist/enc_flag.zip`.
2. Recover the custom S-box and constrain possible RNG states.
3. Roll the state forward to the AES key material.
4. Decrypt candidate plaintexts and accept the one containing `uoftctf{...}`.

## Exact Intermediate Artifacts

- `generated_solve.py` auto-extracts `flag.enc` when missing.
- `generated_solve.py` prints the recovered final flag.
