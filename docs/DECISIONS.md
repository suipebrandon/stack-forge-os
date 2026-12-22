# Decisions Log (append-only)

- 2026-10-19: SRS v0.1 validated; SAS v0.1 drafted. Base = Fedora Kinoite bootc, DE = Plasma 6, UEFI-only MVP-1, NVIDIA deferred. Pending PO sign.
- 2026-10-19: Windows host CANNOT build ISO — builder must be Fedora VM or GH Action. Documented in os/base-image/README.md.
- 2026-10-19: CI fix — quay.io/fedora-atomic-desktops/kinoite:41 returns unauthorized (EOL tag). Switched MVP-1 base to quay.io/fedora/fedora-bootc:42 + plasma-desktop layer. SAS D1 updated: Fedora 42 Bootc, Plasma on top.
- TODO(M0): Key custody for image signing (GH OIDC keyless vs HSM).

- 2026-12-21: Build machine is Ubuntu 26.04 LTS. The Windows warnings above no longer apply. Fedora remains the base of the OS itself.
- 2026-12-21: Base moved from Fedora 42 (end of life since May 2026) to Fedora 45, supported until about December 2027. Fallback: Fedora 44. Approved by Brandon.
- 2026-12-21: Installer is Anaconda for now, because the ISO builder produces it. Calamares is postponed (ADR-003). Approved by Brandon.
- 2026-12-21: SAFETY. The ISO type in use installs unattended and erases the first disk unless a kickstart says otherwise. `config.toml` now makes it interactive, and tests reject disk commands there. ISOs built before today must not be booted on real PCs.
- 2026-12-21: Login screen is Plasma Login Manager instead of SDDM, matching Fedora KDE since Fedora 44.
- 2026-12-21: `greenboot-default-health-checks` left out. They are aimed at servers, and a failed required check can trigger a rollback. Desktop checks come in Stage 3.
- 2026-12-21: Keep bootc-image-builder for the first ISO although it is deprecated; migrate by Stage 3 (ADR-007).
- 2026-12-21: SBOM and signing moved from the build script to Stage 6. The old commands hid their own failures.
- 2026-12-21: CI and local builds use the same `build.sh`. `ci/build-iso.yml` is unused and to be removed.
