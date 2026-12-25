# Stack Forge OS

A Fedora-based desktop OS where people install Linux, Windows, Android and web apps from one store, without choosing the technology that runs them.

**Status: Stage 2 (Stack Store).** The ISO installs and runs in a virtual machine. Nothing is released, and it has not been tested on real hardware. See [docs/ROADMAP.md](docs/ROADMAP.md).

> **Warning:** do not boot any ISO built before 2026-12-21 on a real PC. Those builds used an unattended installer that erases the first disk it finds.

## Build and test

On Ubuntu or another x86_64 Linux system:

```bash
python3 preflight.py                 # quick checks
python3 -m pytest testing            # unit tests
bash os/base-image/build.sh          # builds os/base-image/output/stackforge-mvp1.iso
```

Setup and VM instructions: [os/base-image/README.md](os/base-image/README.md).

## What exists today

| Path | Contents |
|---|---|
| `os/base-image/` | OS image recipe, installer settings, build scripts |
| `os/base-image/files/` | Files copied into the OS: startup animation, login screen, theme, wallpaper, icons |
| `os/branding/` | Logo shapes and the script that draws all artwork |
| `runtime-manager/` | Picks the runtime for an app, and runs Flatpak |
| `stack-store/` | The Store window, the `stack-store` command, app descriptions and their schema: see [its README](stack-store/README.md) |
| `testing/` | Unit tests and the test plan |
| `architecture/` | SAS (design), validation report, decision records (ADRs) |
| `docs/` | Roadmap and decision log |
| `.github/workflows/` | CI: tests, then the ISO build |

Planned folders, created when their stage starts: `desktop/`, `gaming/`, `security/`.

## Starting a new Claude chat

Ask it to read `docs/ROADMAP.md`, `docs/DECISIONS.md` and `architecture/ADRs.md` first.
