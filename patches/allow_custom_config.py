"""Let this build read its own unsigned custom.txt.

Stock RustDesk only accepts a custom.txt signed with RustDesk Ltd's private key
(that is what their paid custom-client generator produces). This removes the
signature check in read_custom_client() so the file made by
scripts/encode_config.py is accepted. Same approach as the rdgen project
(github.com/bryangerlach/rdgen, GPL-3.0), rewritten to fail loudly instead of
building a client that silently ignores its settings.

Run from the root of a RustDesk source checkout.
"""
import sys

PATH = "src/common.rs"
BLOCK = '''    const KEY: &str = "5Qbwsde3unUcJBtrx9ZkvUmwFNoExHzpryHuPUdqlWM=";
    let Some(pk) = get_rs_pk(KEY) else {
        log::error!("Failed to parse public key of custom client");
        return;
    };
    let Ok(data) = sign::verify(&data, &pk) else {
        log::error!("Failed to dec custom client config");
        return;
    };
'''

with open(PATH, encoding="utf-8", newline="") as f:
    src = f.read()
# Upstream sources may carry Windows line endings after a checkout with autocrlf.
crlf = "\r\n" in src
block = BLOCK.replace("\n", "\r\n") if crlf else BLOCK
count = src.count(block)
if count != 1:
    sys.exit(
        f"{PATH}: expected the custom-client signature check exactly once, found {count}. "
        "RustDesk changed read_custom_client(); update this patch for the new version."
    )
with open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(src.replace(block, "", 1))
print(f"{PATH}: custom.txt signature check removed")
