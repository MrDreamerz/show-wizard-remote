# Show Wizard Remote

Remote access to a venue's show computer (first one: the Alia AV computer), under the
Show Wizard name. It is [RustDesk](https://github.com/rustdesk/rustdesk) 1.5.3, the
open-source TeamViewer alternative, rebuilt with our name, icon and locked-down settings.

```
Venue computer (Windows)                 You or your client, anywhere
Show Wizard Remote  ──── RustDesk's public servers ────  RustDesk app (Mac, Windows, iPhone, Android)
receive only, always on        (connection is end-to-end encrypted)      enter ID + password
```

## Connect to a venue

1. Install the free RustDesk app on your Mac, PC or phone: <https://rustdesk.com/download>.
2. Type the venue computer's **ID**, click **Connect**, enter the **password**.

Whoever is at the venue computer sees a window while someone is connected and can
disconnect them from it.

## Put it on a venue computer (Windows 10/11, x64)

1. On that computer, open this repository's **Releases** and download the latest
   `ShowWizardRemote-<version>-setup.zip`.
2. Unzip it, double-click **Install Show Wizard Remote.cmd** and answer **Yes**.
   If SmartScreen says "Windows protected your PC", click **More info > Run anyway**
   (the build isn't code-signed).
3. Choose the remote password when asked (12+ characters, not used anywhere else).
4. Write down the **ID** it shows.
5. Test from your own computer, restart the venue computer, and test again.

The script installs the service (so it works after a reboot and at the sign-in
screen), sets the password, and turns off sleep while plugged in.
To remove it: Windows Settings > Apps > ShowWizardRemote > Uninstall.

## What is locked in

Set in [`config/custom.json`](config/custom.json) and baked into the build, so they
can't be changed on the venue computer:

| Setting | Value | Why |
|---|---|---|
| Who can connect | permanent password only, no "click to accept" | nobody can talk staff into accepting a stranger |
| Mode | receive only | the venue computer can't be used to control others |
| Screen, keyboard, mouse, clipboard, file transfer, remote restart | on | what remote support needs (file transfer moves show files) |
| Terminal, TCP tunnels, camera, audio, printer, session recording | off | not needed, less to attack |
| Block local input | off | staff can always take the mouse back during a show |
| Remote change of settings, LAN discovery, direct IP access | off | only reachable through ID + password |
| Idle sessions | disconnect after 30 min | |
| Update prompts | off | updates come from rebuilding this kit |

## Build the installer

GitHub builds it for free (public repository):
**Actions > Build Windows installer > Run workflow**. It takes about 45-60 minutes,
then the setup zip, `.msi` and `.exe` appear under **Releases**.

The workflow first dry-runs the patches against the RustDesk sources
(`test/check_against_upstream.py`, also runnable on a Mac with `python3`), then follows
RustDesk's own Windows build with the same pinned tool versions.

What the build changes in RustDesk:

- `patches/brand.py`: product name, exe name, every "RustDesk" in the interface text
  (except the "Powered by RustDesk" credit and copyright lines), and the icon (`res/`,
  made from Show Wizard's icon by `scripts/make_icons.py`).
- `patches/allow_custom_config.py`: lets the build read its own unsigned `custom.txt`
  (stock RustDesk only accepts one signed by RustDesk's paid generator).
- `scripts/encode_config.py`: turns `config/custom.json` into that `custom.txt`.

System names (exe, folder, Windows service) are `ShowWizardRemote`: RustDesk 1.5.3
refuses to install under a name with spaces.

## Update RustDesk

1. Put the new tag in `RUSTDESK_VERSION`.
2. Compare the tool versions at the top of the new tag's
   `.github/workflows/flutter-build.yml` (Rust, Flutter, LLVM, vcpkg commit) with
   ours and copy any changes.
3. `python3 test/check_against_upstream.py`, then run the workflow.

## Licence

AGPL-3.0, like RustDesk. The installers are built from
<https://github.com/rustdesk/rustdesk> (AGPL-3.0) plus the patches in this repository,
which is their complete corresponding source. The workflows follow RustDesk's own;
the branding approach comes from [rdgen](https://github.com/bryangerlach/rdgen) (GPL-3.0).
Show Wizard Remote is made by Fonction Scène and is not made or endorsed by RustDesk
or Purslane Tech.
