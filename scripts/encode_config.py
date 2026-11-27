"""Turn config/custom.json into the custom_.txt file RustDesk reads next to its exe.

RustDesk's custom-client file is base64 of a JSON object. Upstream only accepts it
when it is signed with RustDesk's own key; patches/allow_custom_config.py removes
that check from the build, so the plain JSON below is enough.

Usage: python3 scripts/encode_config.py config/custom.json out/custom_.txt
"""
import base64
import json
import re
import sys

# Keys RustDesk 1.5.3 understands at the top level of custom.txt. Anything else at
# the top level is stored as a "hard" setting, which is never what we want by accident.
TOP_LEVEL = {"app-name", "conn-type", "override-settings", "default-settings"}


def build(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    unknown = set(data) - TOP_LEVEL
    if unknown:
        sys.exit(f"Unknown top-level keys in {path}: {sorted(unknown)}")
    name = data.get("app-name", "")
    # RustDesk 1.5.3 refuses to install under any other kind of name.
    if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_-]*", name):
        sys.exit(f"app-name {name!r} must be letters, numbers, - or _ only (no spaces)")
    if data.get("conn-type") not in (None, "incoming", "outgoing"):
        sys.exit("conn-type must be incoming, outgoing, or left out")
    for section in ("override-settings", "default-settings"):
        for k, v in data.get(section, {}).items():
            if not isinstance(v, str):
                sys.exit(f"{section}.{k} must be a string (RustDesk ignores other types)")
    compact = json.dumps(data, separators=(",", ":"), ensure_ascii=True)
    return base64.b64encode(compact.encode("ascii")).decode("ascii")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    encoded = build(sys.argv[1])
    with open(sys.argv[2], "w", encoding="ascii", newline="") as f:
        f.write(encoded)
    print(f"Wrote {sys.argv[2]} ({len(encoded)} chars)")
