# STM32470M1C

- The input gate lives in the handler starting at `0x0800fd62`.
- `0x080100ca` parses a 36-character UUID-like string by ignoring `-` and requiring exactly 32 hex nibbles.
- `0x080100be` jumps into `0x08012bf8`, which performs the real validation:
  - CRC-CCITT style check over bytes `0..13` with init `0x1d0f` and poly `0x1021`.
  - Bytes `14..15` must equal that CRC in little-endian form.
  - The 16-byte input is XORed with the static key at `0x08013c18`.
  - A nibble-selected pair from the table at `0x08013c28` must both equal `0x41` after the XOR.
- One valid unlock UUID is:

`65576dde-8337-1943-ae10-cf8df1795c74`

- After the UUID succeeds, the callback path enables the LED task at `0x08000510`.
- That task is a compiler-lowered state machine which encodes a Morse-like stream with:
  - `0x4f` = long on
  - `0x1b` = short on/off
  - `0x35` = extra inter-letter gap
- Decoding the full state sequence yields the Base32 payload:

`OB2G263DGRHF66JQOVPVGM3FL52EQM27NQYWO2BXONPTCM3CHEZDEYRVMIZWIZBYGYZGC`

- Base32-decoding that gives:

`ptm{c4N_y0u_S3e_tH3_l1gh7s_13b922b5b3dd862a`

- Re-encoding the completed flag shows the next Base32 suffix should be `7I`. The observed last blink only emits the prefix `--.`, which is the start of Morse `7` (`--...`), so the firmware truncates during the closing brace.
- Recovered flag:

`ptm{c4N_y0u_S3e_tH3_l1gh7s_13b922b5b3dd862a}`

- Replay:

```bash
python artifacts/solve_uuid.py
python artifacts/recover_flag.py
```
