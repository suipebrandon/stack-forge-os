# Stack Forge OS

A Fedora-based desktop OS where people install Linux, Windows, Android and web apps from one store, without choosing the technology that runs them.

**Status: Stage 0 (foundation).** Nothing is released, and the ISO has not yet passed a boot test. See [docs/ROADMAP.md](docs/ROADMAP.md).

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
| `os/base-image/` | OS image recipe, installer settings, build script |
| `runtime-manager/` | Resolver prototype: picks the runtime for an app |
| `stack-store/` | App metadata schema and an example |
| `testing/` | Unit tests and the test plan |
| `architecture/` | SAS (design), validation report, decision records (ADRs) |
| `docs/` | Roadmap and decision log |
| `.github/workflows/` | CI: tests, then the ISO build |

Planned folders, created when their stage starts: `desktop/`, `gaming/`, `security/`.

## Starting a new Claude chat

Ask it to read `docs/ROADMAP.md`, `docs/DECISIONS.md` and `architecture/ADRs.md` first.
