#!/usr/bin/env python3

import base64


OBSERVED_BASE32 = "OB2G263DGRHF66JQOVPVGM3FL52EQM27NQYWO2BXONPTCM3CHEZDEYRVMIZWIZBYGYZGC"
OBSERVED_FINAL_MORSE_PREFIX = "--."
MORSE_SEVEN = "--..."


def main() -> None:
    partial = base64.b32decode(
        OBSERVED_BASE32 + "=" * ((8 - len(OBSERVED_BASE32) % 8) % 8),
        casefold=True,
    ).decode()
    flag = partial + "}"

    reencoded = base64.b32encode(flag.encode()).decode().rstrip("=")
    assert reencoded.startswith(OBSERVED_BASE32)

    suffix = reencoded[len(OBSERVED_BASE32):]
    assert suffix == "7I"

    # The firmware stops after transmitting the prefix of Morse '7'.
    assert MORSE_SEVEN.startswith(OBSERVED_FINAL_MORSE_PREFIX)

    print(flag)


if __name__ == "__main__":
    main()
