from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md",
    "LICENSE",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "docs/PRODUCT_REQUIREMENTS.md",
    "docs/ARCHITECTURE.md",
    "docs/DATABASE_SCHEMA.md",
    "docs/API_SPECIFICATION.md",
    "docs/SECURITY_MODEL.md",
    "docs/MODERATION_POLICY.md",
    "docs/VERIFICATION_POLICY.md",
    "docs/BROWSER_INTEGRATION.md",
    "docs/ROADMAP.md",
    ".github/workflows/ci.yml",
]

missing = [path for path in REQUIRED if not (ROOT / path).is_file()]
if missing:
    print("Missing required foundation files:")
    for path in missing:
        print(f"- {path}")
    sys.exit(1)

license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
if "Apache License" not in license_text or "Version 2.0" not in license_text:
    print("LICENSE does not appear to contain the Apache License 2.0 text.")
    sys.exit(1)

requirements = (ROOT / "docs/PRODUCT_REQUIREMENTS.md").read_text(encoding="utf-8")
for phrase in ("arbitrary server-side URL fetching", "authenticity", "availability", "risk"):
    if phrase.lower() not in requirements.lower():
        print(f"Product requirements missing required safety concept: {phrase}")
        sys.exit(1)

print(f"Validated {len(REQUIRED)} required foundation files and core policy markers.")
