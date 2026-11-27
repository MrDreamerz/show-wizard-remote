"""Build every icon file the Windows client needs from one square PNG.

macOS only (resizes with the built-in `sips`). Run when the icon changes:
    python3 scripts/make_icons.py ../desktop/build/icon.png
and commit what it writes to res/.
"""
import base64
import os
import struct
import subprocess
import sys
import tempfile

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "res")


def resized(src, size, out):
    subprocess.run(["sips", "-s", "format", "png", "-z", str(size), str(size), src, "--out", out],
                   check=True, stdout=subprocess.DEVNULL)
    with open(out, "rb") as f:
        return f.read()


def write_ico(path, pngs):
    """ICO with PNG-compressed entries (read by Windows Vista and later)."""
    header = struct.pack("<HHH", 0, 1, len(pngs))
    offset = 6 + 16 * len(pngs)
    entries, blobs = b"", b""
    for size, data in pngs:
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset)
        blobs += data
        offset += len(data)
    with open(path, "wb") as f:
        f.write(header + entries + blobs)


def main(src):
    os.makedirs(RES, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        def png(size):
            return resized(src, size, os.path.join(tmp, f"{size}.png"))

        sizes = [256, 128, 96, 64, 48, 40, 32, 24, 20, 16]
        write_ico(os.path.join(RES, "icon.ico"), [(s, png(s)) for s in sizes])
        # The tray reads the largest entry, so keep it a single 32 px image like upstream.
        write_ico(os.path.join(RES, "tray-icon.ico"), [(32, png(32))])
        for name, size in [("icon.png", 1024), ("32x32.png", 32), ("64x64.png", 64),
                           ("128x128.png", 128), ("128x128@2x.png", 256),
                           ("app-icon-64.png", 64)]:
            with open(os.path.join(RES, name), "wb") as f:
                f.write(png(size))
        b64 = base64.b64encode(png(256)).decode("ascii")
        with open(os.path.join(RES, "icon.svg"), "w", encoding="ascii") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                    'width="256" height="256" viewBox="0 0 256 256">'
                    f'<image width="256" height="256" xlink:href="data:image/png;base64,{b64}"/></svg>\n')
    print("Wrote", ", ".join(sorted(os.listdir(RES))))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(os.path.abspath(sys.argv[1]))
