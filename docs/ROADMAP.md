# Stack Forge OS: Roadmap to 1.0

Updated 2026-12-25. Plan for one person plus Claude, at 10-15 hours a week.
Times are estimates, not promises.

**Rule: a stage starts only when the previous stage has passed its gate, with evidence** (screenshot, log or test result).

Claude writes the code. Brandon owns the product: runs builds, tests on real machines, makes decisions, holds accounts and signing keys, reviews and commits.

| Stage | Deliverable | Gate | Estimate |
|---|---|---|---|
| **0. Foundation (done)** | Working build machine, honest build scripts, consistent docs | `preflight.py` and `pytest` pass; a failed build shows as failed | 2-3 days |
| **1. Bootable OS** (M1) **(done 2026-12-25)** | Fedora 45 + Plasma ISO with Flathub | ISO installs in a VM, reaches the desktop, runs GNOME Calculator from Flathub | 2-3 weeks |
| **1b. Branding (done 2026-12-25)** | Startup animation, login screen, wallpaper, theme, system name | The VM starts with the Stack Forge OS animation, login screen and desktop | about 1 week |
| **2. Stack Store (we are here)** (M2) | Validator, Flatpak backend, install/remove commands, Store app | 20 Linux apps install and remove cleanly, permissions shown | 3-4 weeks |
| **3. Alpha** | Store in the ISO, first-run setup, updates, rollback | A deliberately broken update rolls back by itself | 2-3 weeks |
| **4. Windows and games** (M3) | Wine and Proton backends, compatibility list | 10 apps and 5 games tested and labelled | 4-5 weeks |
| **5. Web and Android** (M4) | Web app installer, Waydroid backend marked Experimental | 5 web apps and 3 Android apps tested | 3-4 weeks |
| **6. Security and hardware** | Signed images, SBOM, Secure Boot, hardware matrix | Works on 3 different PCs | 3-4 weeks |
| **7. Beta to 1.0** (M5) | Outside testers, bug fixes, user guide, website | 10+ testers, no serious open bugs, outside security review | 8-10 weeks |

Total: roughly 6-8 months. Alpha after about 2 months.

## Stage 0 checklist
- [x] SRS v0.1 read and validated
- [x] Build machine: Ubuntu 26.04 LTS, Podman 5.7, KVM working, 143 GB free
- [x] Base moved from Fedora 42 (end of life) to Fedora 45
- [x] Build scripts fail when something goes wrong
- [x] Remove unused `ci/build-iso.yml`
- [x] Review and commit the Stage 0 changes
- [x] First real build of the ISO (GitHub Actions)

## Stage 1 results (2026-12-25, QEMU with UEFI, blank 40 GB virtual disk)
- [x] The installer waits for the user to choose a disk
- [x] Installs and starts without the ISO, reaches the Plasma desktop
- [x] Flathub is configured; GNOME Calculator installs and opens
- [x] `sudo` works in the installed system
- [ ] Not tested yet: real hardware, sound, Wi-Fi, suspend

## Stage 2 checklist
- [x] `stack-store` command: list, info, install, remove, open, check
- [x] Permissions in plain words, read live from Flathub before installing
- [x] First 20 app descriptions, plus 5 free games, Steam and Heroic
- [ ] `stack-store check --online` passes on a real computer
- [ ] All 27 apps tested by hand (T-014)
- [x] Store window, from the approved design. Tested with Flatpak and a local test source, not yet with Flathub
- [x] Store added to the OS image recipe
- [x] A real image build with the Store passes (GitHub Actions, 2026-12-25)
- [x] The Store opens in the VM and shows Calculator, installed earlier, as "Open" (2026-12-25)
- [ ] The rest of T-015: install, stop, update and remove an app in the VM, and the offline message
- [x] All of Flathub in the window: categories, search, games. Tested with a stand-in, not yet with the real Flathub (T-017)
- [x] Windows page: Linux apps that replace Windows apps. Running .exe files comes in Stage 4

## Stage 4, started early at Brandon's request
- [x] Windows apps install, open, update and are removed from the Store window; the engine is never shown
- [x] First Windows apps in the Store, and the user's own .exe and .msi files
- [ ] T-018 in the VM
- [ ] Search a large library of Windows apps (winget list)
- [ ] Games library

## Stage 3 must also handle
- Publishing the image to a registry. Until then installed systems point at a local image name and `bootc upgrade` cannot work.
- Our own greenboot health checks for a desktop.
- Replacing the deprecated ISO builder (ADR-007).

## If time runs short, cut in this order
1. Android (Waydroid)
2. NVIDIA support
3. Games

After Stage 3 there is a real choice: polish the alpha and release a Linux-apps-only 1.0.

## After 1.0
Plan a few hours every week for security updates. Fedora supports each release for about 13 months, so the base must move forward about once a year.
