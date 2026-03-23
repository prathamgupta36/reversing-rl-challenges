# Training Spec

- `challenge_id`: `umdctf2025_deobfuscation`
- `skills`: `xor-decode`, `assembly-constant-extraction`
- `final_flag`: `UMDCTF{r3v3R$E-i$_Th3_#B3ST#_4nT!-M@lW@r3_t3chN!Qu3}`
- `artifacts`: `flag`, `src/flag.asm`, `generated_solve.py`, `verify.sh`
- `tools_required`: `python3`

## Minimal Intended Solve Path

1. Recover the `encrypted_flag` and `key_bytes` arrays from the assembly source.
2. XOR them element-wise.
3. Print the resulting plaintext flag.

## Exact Intermediate Artifacts

- `generated_solve.py` prints the recovered flag deterministically.
