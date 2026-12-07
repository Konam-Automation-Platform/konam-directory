"""Strict syntax and checksum validation for Tor v3 onion addresses."""

import base64
import binascii
import hashlib
import re

ONION_V3_PATTERN = re.compile(r"^[a-z2-7]{56}\.onion$", re.IGNORECASE)
ONION_VERSION = b"\x03"


def is_valid_v3_onion_address(value: str) -> bool:
    """Return True only for a correctly encoded and checksummed v3 address."""
    if not isinstance(value, str) or not ONION_V3_PATTERN.fullmatch(value):
        return False

    encoded = value[:-6].lower()
    try:
        decoded = base64.b32decode(encoded.upper())
    except (binascii.Error, ValueError):
        return False

    if len(decoded) != 35:
        return False

    public_key, checksum, version = decoded[:32], decoded[32:34], decoded[34:35]
    if version != ONION_VERSION:
        return False

    expected = hashlib.sha3_256(b".onion checksum" + public_key + version).digest()[:2]
    return checksum == expected
