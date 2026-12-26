# Test Plan — gated per milestone (SRS §21)

## M1 gates (bootable ISO) — must ALL pass
- T-000 SAFETY: the installer asks which disk to use and changes nothing before the user confirms
- T-001 ISO boots in QEMU with UEFI and reaches the installer (command in `os/base-image/README.md`)
- T-002 Anaconda install to a blank 40GB virtual disk completes, reboot without ISO reaches the login screen and desktop
- T-003 Network + audio smoke: `nmcli`, speaker-test via PipeWire
- T-004 Flatpak hello: `flatpak install flathub org.gnome.Calculator -y && flatpak run ...` launches
- T-005 (moved to Stage 3, needs a published image) Update+rollback: `bootc upgrade --check`, stage dummy, `greenboot` health, rollback to previous deployment
- T-006 Boot time: `systemd-analyze` record (target ≤45s VM)

## M2 gates
- T-010 `python3 -m pytest testing` 100% pass
- T-011 schema validator rejects bad metadata (unknown architecture or runtime, wrong type/runtime pair): `testing/test_schema.py`
- T-012 `stack-store` installs, opens and removes an app; it appears in the app menu; permissions are shown first
- T-013 `stack-store check --online` finds every app on Flathub
- T-014 all apps in `stack-store/apps` install, open and are removed; change `compatibility` to `verified` only after this
- T-015 the Store window opens in the VM (from the panel for new accounts, from the menu for older ones); install, stop an install, open, update and remove one app; turn the network off and check that it explains the problem
- T-016 lock the screen (Meta+L) and wake from sleep: the Stack Forge wallpaper shows, for an old account and a new one
- T-017 in the VM: every category on the left shows apps from Flathub with icons, "Show more" adds apps, a search finds an app that is not one of our picks, and that app installs, opens and is removed
- T-018 in the VM: install Notepad++ from "Windows apps", open it from the Store and from the app menu, save a file in Documents and find it in Documents/Windows apps, close it, remove it. Then open an .exe of your own from the Downloads folder. The word Wine appears nowhere

Done outside the VM on 2026-12-26 with an older engine (Wine 9): 7-Zip, MPC-HC, Notepad++ and WinMerge installed and opened; stopping, a wrong file, removal and reinstalling worked; other personal files were not visible to a test app. SumatraPDF and PuTTY were not tried.

## Hardware matrix (SRS §21, §30) — fill before Beta
| Machine | CPU/GPU | RAM | Result M1 | Notes |
|---|---|---|---|---|
| VM QEMU | virtio | 4GB | | baseline |
| Laptop Intel iGPU | | 8GB | | |
| Desktop AMD dGPU | | 16GB | | |
| NVIDIA (MVP-2) | | | DEFERRED | needs MOK |

## Compatibility DB (SRS §11)
`testing/compatibility.csv`: app,version,runtime,host,result,log_link — start with 5 rows in M2/M3.
