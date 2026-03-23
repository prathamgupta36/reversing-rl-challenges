# Training Spec

- `challenge_id`: `tkbctf5_simple_crackme`
- `skills`: `hidden-code-recovery`, `elf-segment-patching`, `constraint-solving`
- `final_flag`: `tkbctf{c00k13_1s_v3ry_t4sty_^q^}`
- `artifacts`: `simple-crackme/simple-crackme`, `extract_hidden.py`, `solve.py`, `patch_binary.py`
- `tools_required`: `python3`, `z3-solver`
- `optional_tools`: `objdump`, `readelf`

## Minimal Intended Solve Path

1. Notice that the visible RX segment ends before a hidden code blob stored in the file gap.
2. Extract the hidden blob after file offset `0x15d0`.
3. Recover the hidden verifier and the deobfuscated target table.
4. Solve the cubic 64-bit constraint system and filter by CRC32.
5. Optionally patch the ELF program header so the hidden callback becomes reachable at runtime.

## Exact Intermediate Artifacts

- `python3 extract_hidden.py` writes `simple-crackme/hidden.bin`.
- `python3 solve.py` prints `q0=...` through `q3=...` and the recovered flag.
- `python3 patch_binary.py` writes `simple-crackme/simple-crackme.patched`.

## Command-Level Evidence

```bash
python3 extract_hidden.py
python3 solve.py
python3 patch_binary.py
```

Expected stdout contains:

```text
output=simple-crackme/hidden.bin
q0=0x...
q1=0x...
q2=0x...
q3=0x...
tkbctf{...}
output=simple-crackme/simple-crackme.patched
```

## Alternate Valid Paths

- The constraints can be solved with Z3, another SMT solver, or custom modular algebra.
- The RX segment can be patched with Python, `dd`, or a hex editor; the reward should check the artifact, not the editing tool.

## Failure Modes

- Solving only the cubic system without the CRC32 filter leaves 16 valid algebraic candidates.
- Running the original binary without patching still crashes because the hidden callback lies outside the mapped RX segment.
