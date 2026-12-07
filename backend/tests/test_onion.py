import base64
import hashlib

import pytest
from pydantic import ValidationError

from app.onion import is_valid_v3_onion_address
from app.schemas import PublicListing


def make_v3_address() -> str:
    public_key = bytes(range(32))
    version = b"\x03"
    checksum = hashlib.sha3_256(b".onion checksum" + public_key + version).digest()[:2]
    return base64.b32encode(public_key + checksum + version).decode("ascii").lower() + ".onion"


def test_accepts_valid_v3_address():
    assert is_valid_v3_onion_address(make_v3_address())


@pytest.mark.parametrize(
    "value",
    [
        "example.onion",
        "a" * 56 + ".onion",
        "http://" + "a" * 56 + ".onion",
        "a" * 56 + ".onion/path",
        "a" * 56 + ".onion:443",
        "",
    ],
)
def test_rejects_invalid_or_non_v3_addresses(value):
    assert not is_valid_v3_onion_address(value)


def test_public_schema_rejects_private_moderation_fields():
    with pytest.raises(ValidationError):
        PublicListing.model_validate(
            {
                "id": "00000000-0000-0000-0000-000000000001",
                "name": "Example",
                "onion_address": make_v3_address(),
                "description": "Public description",
                "category": "research",
                "authenticity_status": "UNVERIFIED",
                "availability_status": "UNKNOWN",
                "risk_status": "NO_KNOWN_CONCERNS_REPORTED",
                "submitter_email": "private@example.invalid",
                "moderator_notes": "private",
            }
        )
