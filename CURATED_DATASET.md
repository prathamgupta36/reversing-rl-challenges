# Curated Reversing Dataset

This directory is a GitHub-friendly subset of the larger `CTF` corpus.

All paths below are relative to this folder and use the `./rev/...` layout.

Some challenge folders were imported from:

- `https://github.com/prathamgupta36/rl-based-vuln-analysis.git`

## Included Challenges

These challenges currently satisfy the practical requirements from `INFORMATION.md`: they are local, deterministic enough for reward-based training, and include either checked-in solvers or explicit artifact-producing analysis scripts.

- `./rev/buckeye2025_befuddled`
  Tools: `python3`
  Why included: local VM reversal with dense intermediate gate-trace artifacts.

- `./rev/dicectf2026_bedtime`
  Tools: `python3`, `gdb`
  Why included: reproducible runtime-table extraction plus a checked-in solver.

- `./rev/dicectf2026_interpreter_required`
  Tools: `python3`
  Why included: parser/interpreter lifting with a checked-in solver.

- `./rev/lactf2026_lactf1986`
  Tools: `python3`
  Why included: promoted into the curated set by adding `solve.py` and `TRAINING.md`.

- `./rev/lactf2026_ooo`
  Tools: `python3`
  Why included: deterministic local warmup; simple but still rewardable.

- `./rev/lactf2026_starless_c`
  Tools: `python3`, `capstone`
  Why included: strong local state-machine/graph-search reverse task.

- `./rev/lactf2026_thefish`
  Tools: `python3`
  Why included: promoted into the curated set by adding `solve.py` and `TRAINING.md`.

- `./rev/m0leconfinals2026_stm32470m1c`
  Tools: `python3`
  Why included: embedded target with checked-in milestone scripts.

- `./rev/tamuctf2026_challenge7`
  Tools: `python3`, `unicorn`
  Why included: self-modifying VM challenge with a checked-in solver and strong intermediate artifacts.

- `./rev/tamuctf2026_skretch`
  Tools: `python3`, `numpy`, `scipy`
  Why included: large but local artifact-recovery task with clear machine-checkable outputs.

- `./rev/tkbctf5_readme_pdf`
  Tools: `python3`
  Why included: deterministic local warmup based on PDF JavaScript extraction.

- `./rev/tkbctf5_simple_crackme`
  Tools: `python3`, `z3-solver`
  Why included: promoted into the curated set by adding `extract_hidden.py`, `solve.py`, `patch_binary.py`, and `TRAINING.md`.

- `./rev/minuteman2025_doom_ma_geddon`
  Tools: `python3`, `angr`
  Why included: imported from `rl-based-vuln-analysis`; already had a generated solver and verification harness, and now also has a local `TRAINING.md`.

- `./rev/minuteman2025_frozenbinary`
  Tools: `python3`
  Why included: imported from `rl-based-vuln-analysis`; patch-and-run challenge with local generated solver and verification harness.

- `./rev/minuteman2025_powerpuff`
  Tools: `python3`
  Why included: imported from `rl-based-vuln-analysis`; deterministic XOR decode with local generated solver and verification harness.

- `./rev/umdctf2025_cmsc351`
  Tools: `python3`
  Why included: imported from `rl-based-vuln-analysis`; path-recovery challenge with checked-in solve path, generated solver, and a local working-directory fix.

- `./rev/umdctf2025_deobfuscation`
  Tools: `python3`
  Why included: imported from `rl-based-vuln-analysis`; deterministic assembly-constant XOR recovery with local generated solver and verification harness.

- `./rev/b01lers2025_what`
  Tools: `python3`
  Why included: imported from `rl-based-vuln-analysis`; good VM/inverse-execution task with generated solver and verification harness.

- `./rev/uoftctf2025_encrypted_flag`
  Tools: `python3`
  Why included: imported from `rl-based-vuln-analysis`; strong state-recovery/crypto-reversal task, and the copied solver now auto-extracts `flag.enc`.

- `./rev/uoftctf2025_highly_optimized`
  Tools: `python3`
  Why included: imported from `rl-based-vuln-analysis`; local bytecode/algebraic-simplification challenge with generated solver and verification harness.

## Not Included Yet

These source-repo challenges still need more work before they belong in this curated subset.

- `threesatproblem`
  Why not included yet: strong candidate, but still missing a checked-in solver and explicit machine-checkable intermediate artifacts.

- `flagfinder`
  Why not included yet: only docs are present locally; the actual challenge artifact is missing.

- `hyper-neighbor`
  Why not included yet: the core solution depends on cache-timing side channels, which are a poor fit for low-noise RL rewards.

- `binary-in-the-future`
  Why not included yet: solving depends on Docker plus Intel SDE and an external tool download.

- remote/service-generated tasks such as `anotheronion`, `explorer`, `red-and-black`, `ptmics`
  Why not included yet: not self-contained enough for stable local training.

- reverse folders without a structured local solve spec
  Why not included yet: they may contain artifacts, but they still lack solver scripts or rewardable writeups.
