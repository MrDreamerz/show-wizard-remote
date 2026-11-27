"""Rename RustDesk to Show Wizard Remote and swap in our icon.

Run from the root of a RustDesk 1.5.3 source checkout:
    python3 <kit>/patches/brand.py <kit>

Every replacement must match, or the script stops: a silent miss would ship a
client that still says RustDesk somewhere. Copyright lines and the
"Powered by RustDesk" credit are left as they are on purpose.
"""
import glob
import os
import shutil
import sys

DISPLAY = "Show Wizard Remote"   # what people read
APP = "ShowWizardRemote"         # exe, folder, service and registry name (no spaces allowed)


def edit(path, pairs):
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    for old, new in pairs:
        n = text.count(old)
        if n == 0:
            sys.exit(f"{path}: did not find {old!r}. RustDesk changed this file; update brand.py.")
        text = text.replace(old, new)
        print(f"{path}: {old!r} -> {new!r} ({n}x)")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def main(kit):
    for toml in ("Cargo.toml", "libs/portable/Cargo.toml"):
        edit(toml, [
            ('description = "RustDesk Remote Desktop"', f'description = "{DISPLAY}"'),
            ('ProductName = "RustDesk"', f'ProductName = "{DISPLAY}"'),
            ('FileDescription = "RustDesk Remote Desktop"', f'FileDescription = "{DISPLAY}"'),
            ('OriginalFilename = "rustdesk.exe"', f'OriginalFilename = "{APP}.exe"'),
        ])

    edit("flutter/windows/runner/Runner.rc", [
        ('VALUE "FileDescription", "RustDesk Remote Desktop"', f'VALUE "FileDescription", "{DISPLAY}"'),
        ('VALUE "InternalName", "rustdesk"', f'VALUE "InternalName", "{APP}"'),
        ('VALUE "OriginalFilename", "rustdesk.exe"', f'VALUE "OriginalFilename", "{APP}.exe"'),
        ('VALUE "ProductName", "RustDesk"', f'VALUE "ProductName", "{DISPLAY}"'),
    ])

    # Interface text in every language. Only the capitalised product name is
    # replaced (the lowercase translation keys stay), and the credit line stays.
    changed = 0
    for path in sorted(glob.glob("src/lang/*.rs")):
        with open(path, encoding="utf-8", newline="") as f:
            lines = f.readlines()
        out = []
        for line in lines:
            if "RustDesk" in line and '"powered_by_me"' not in line:
                line = line.replace("RustDesk", DISPLAY)
                changed += 1
            out.append(line)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.writelines(out)
    if changed < 100:
        sys.exit(f"src/lang: only {changed} lines renamed; expected hundreds. Check the language files.")
    print(f"src/lang: {changed} lines renamed")

    res = os.path.join(kit, "res")
    for name in ("icon.png", "icon.ico", "tray-icon.ico", "32x32.png", "64x64.png",
                 "128x128.png", "128x128@2x.png"):
        if not os.path.isfile(os.path.join("res", name)):
            sys.exit(f"res/{name} is not in the RustDesk tree any more; update brand.py.")
        shutil.copyfile(os.path.join(res, name), os.path.join("res", name))
    shutil.copyfile(os.path.join(res, "icon.svg"), "flutter/assets/icon.svg")
    # The app looks for assets/icon.png before icon.svg (title bar, tray, small window).
    shutil.copyfile(os.path.join(res, "app-icon-64.png"), "flutter/assets/icon.png")
    shutil.copyfile(os.path.join(res, "icon.ico"), "flutter/windows/runner/resources/app_icon.ico")
    print("icons replaced")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(os.path.abspath(sys.argv[1]))
