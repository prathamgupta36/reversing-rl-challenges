#!/usr/bin/env python3

KEY = bytes.fromhex("65576d9f83371943ae10cf8db0790f24")
PAIR_TABLE = [
    tuple(bytes.fromhex("030c0806020804050501040a01030b05030405060d0a0705020903090a08040a")[i:i + 2])
    for i in range(0, 32, 2)
]


def crc16_ccitt_custom(data: bytes) -> int:
    crc = 0x1D0F
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def parse_uuid_like_firmware(text: str) -> bytes | None:
    if len(text) != 36:
        return None

    out = bytearray(16)
    nibble_index = 0
    for ch in text:
        if ch == "-":
            continue
        if nibble_index == 32:
            return None
        if "0" <= ch <= "9":
            value = ord(ch) - ord("0")
        elif "a" <= ch <= "f":
            value = ord(ch) - ord("a") + 10
        elif "A" <= ch <= "F":
            value = ord(ch) - ord("A") + 10
        else:
            return None

        byte_index = nibble_index >> 1
        if nibble_index & 1:
            out[byte_index] |= value
        else:
            out[byte_index] = value << 4
        nibble_index += 1

    if nibble_index != 32:
        return None
    return bytes(out)


def firmware_check(uuid_bytes: bytes) -> bool:
    if len(uuid_bytes) != 16:
        return False

    crc = crc16_ccitt_custom(uuid_bytes[:14])
    expected_crc = uuid_bytes[14] | (uuid_bytes[15] << 8)
    if crc != expected_crc:
        return False

    mixed = bytes(a ^ b for a, b in zip(uuid_bytes, KEY))
    first, second = PAIR_TABLE[mixed[0] & 0xF]
    return mixed[first] == 0x41 and mixed[second] == 0x41


def build_one_valid_uuid() -> str:
    mixed = bytearray(16)
    mixed[0] = 0x00
    first, second = PAIR_TABLE[mixed[0] & 0xF]
    mixed[first] = 0x41
    mixed[second] = 0x41

    uuid_bytes = bytearray(a ^ b for a, b in zip(KEY, mixed))
    crc = crc16_ccitt_custom(uuid_bytes[:14])
    uuid_bytes[14] = crc & 0xFF
    uuid_bytes[15] = crc >> 8

    hex_text = uuid_bytes.hex()
    return (
        f"{hex_text[:8]}-{hex_text[8:12]}-{hex_text[12:16]}-"
        f"{hex_text[16:20]}-{hex_text[20:]}"
    )


def main() -> None:
    candidate = build_one_valid_uuid()
    parsed = parse_uuid_like_firmware(candidate)
    assert parsed is not None
    assert firmware_check(parsed)
    print(candidate)


if __name__ == "__main__":
    main()
