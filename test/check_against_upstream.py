"""Dry-run the build patches against the real RustDesk sources, on this Mac.

Downloads only the files the patches touch (from github.com/rustdesk/rustdesk at
the tag in RUSTDESK_VERSION), applies patches/*.py to them in a temp folder and
checks the result, so a broken patch shows up here in a minute instead of 45
minutes into a cloud build. Needs network access; no GitHub login.

    python3 test/check_against_upstream.py
"""
import base64
import filecmp
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

KIT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TAG = open(os.path.join(KIT, "RUSTDESK_VERSION")).read().strip()
RAW = f"https://raw.githubusercontent.com/rustdesk/rustdesk/{TAG}/"
API = "https://api.github.com/repos/rustdesk/rustdesk"
failures = []


def get(url):
    headers = {"User-Agent": "show-wizard-remote-check"}
    # On GitHub Actions, use the run's token so shared runner IPs don't hit the anonymous rate limit.
    if os.environ.get("GITHUB_TOKEN") and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


def main():
    tree = json.loads(get(f"{API}/git/trees/{TAG}?recursive=1"))["tree"]
    paths = {t["path"]: t for t in tree}
    wanted = ["Cargo.toml", "libs/portable/Cargo.toml", "flutter/windows/runner/Runner.rc",
              "src/common.rs", "libs/base/src/config/keys.rs", "flutter/assets/icon.svg",
              "flutter/windows/runner/resources/app_icon.ico"]
    wanted += [f"res/{n}" for n in ("icon.png", "icon.ico", "tray-icon.ico", "32x32.png",
                                     "64x64.png", "128x128.png", "128x128@2x.png")]
    wanted += sorted(p for p in paths if re.fullmatch(r"src/lang/[^/]+\.rs", p))
    missing = [p for p in wanted if p not in paths]
    check(not missing, f"all patched files exist at {TAG} {missing or ''}")
    hbb_sha = paths["libs/hbb_common"]["sha"]

    with tempfile.TemporaryDirectory() as root:
        for p in wanted:
            if p in paths:
                os.makedirs(os.path.join(root, os.path.dirname(p)), exist_ok=True)
                with open(os.path.join(root, p), "wb") as f:
                    f.write(get(RAW + p))
        hbb_config = get(f"https://raw.githubusercontent.com/rustdesk/hbb_common/{hbb_sha}/src/config.rs").decode()
        keys_rs = open(os.path.join(root, "libs/base/src/config/keys.rs"), encoding="utf-8").read()
        print(f"fetched {len(wanted)} files from rustdesk {TAG}")

        for script in ("allow_custom_config.py", "brand.py"):
            args = [sys.executable, os.path.join(KIT, "patches", script)]
            if script == "brand.py":
                args.append(KIT)
            r = subprocess.run(args, cwd=root, capture_output=True, text=True)
            check(r.returncode == 0, f"{script} runs cleanly" + ("" if r.returncode == 0 else f"\n{r.stdout}{r.stderr}"))

        common = open(os.path.join(root, "src/common.rs"), encoding="utf-8").read()
        body = common.split("pub fn read_custom_client(config: &str) {", 1)[1].split("\n}\n", 1)[0]
        check("sign::verify" not in body and "decode64(config)" in body,
              "read_custom_client decodes custom.txt without the signature check")

        cargo = open(os.path.join(root, "Cargo.toml"), encoding="utf-8").read()
        check('ProductName = "Show Wizard Remote"' in cargo and 'OriginalFilename = "ShowWizardRemote.exe"' in cargo,
              "Cargo.toml product name and exe name")
        check("Purslane" in cargo, "Cargo.toml keeps RustDesk's copyright line")
        rc = open(os.path.join(root, "flutter/windows/runner/Runner.rc"), encoding="utf-8").read()
        check('"ProductName", "Show Wizard Remote"' in rc and "RustDesk" not in rc, "Runner.rc renamed")

        en = open(os.path.join(root, "src/lang/en.rs"), encoding="utf-8").read()
        check('("powered_by_me", "Powered by RustDesk")' in en, "credit line kept")
        left = [l for l in en.splitlines() if "RustDesk" in l and "powered_by_me" not in l]
        check(not left, f"no other RustDesk text in English {left[:3]}")
        fr = open(os.path.join(root, "src/lang/fr.rs"), encoding="utf-8").read()
        check("Show Wizard Remote" in fr, "French text renamed too")

        for ours, theirs in [("icon.ico", "res/icon.ico"), ("tray-icon.ico", "res/tray-icon.ico"),
                             ("icon.png", "res/icon.png"), ("icon.svg", "flutter/assets/icon.svg"),
                             ("icon.ico", "flutter/windows/runner/resources/app_icon.ico"),
                             ("app-icon-64.png", "flutter/assets/icon.png")]:
            check(filecmp.cmp(os.path.join(KIT, "res", ours), os.path.join(root, theirs), shallow=False),
                  f"{theirs} is our icon")

    # Settings: every key must be one RustDesk defines, or it is silently ignored.
    custom = json.load(open(os.path.join(KIT, "config/custom.json"), encoding="utf-8"))
    known = set(re.findall(r'pub const OPTION_[A-Z0-9_]+: &str =\s*"([^"]+)"', keys_rs + hbb_config))
    for section in ("override-settings", "default-settings"):
        for k in custom.get(section, {}):
            check(k in known, f"{section}: {k} is a RustDesk {TAG} setting")
    for k, v in [("approve-mode", "password"), ("verification-method", "use-permanent-password"),
                 ("enable-terminal", "N"), ("enable-tunnel", "N"), ("direct-server", "N"),
                 ("enable-lan-discovery", "N"), ("allow-remote-config-modification", "N"),
                 ("enable-block-input", "N")]:
        check(custom["override-settings"].get(k) == v, f"locked down: {k} = {v}")

    r = subprocess.run([sys.executable, os.path.join(KIT, "scripts/encode_config.py"),
                        os.path.join(KIT, "config/custom.json"), "/dev/stdout"], capture_output=True, text=True)
    encoded = r.stdout.splitlines()[0][: r.stdout.find("Wrote")] if r.returncode == 0 else ""
    try:
        decoded = json.loads(base64.b64decode(encoded))
    except Exception:
        decoded = None
    check(decoded == custom, "custom.txt decodes back to config/custom.json")

    print(f"\n{'All checks passed' if not failures else str(len(failures)) + ' check(s) failed'}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
