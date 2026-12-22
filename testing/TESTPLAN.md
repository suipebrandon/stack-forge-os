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
- T-012 install/uninstall Flatpak via resolver CLI, .desktop appears, permissions shown

## Hardware matrix (SRS §21, §30) — fill before Beta
| Machine | CPU/GPU | RAM | Result M1 | Notes |
|---|---|---|---|---|
| VM QEMU | virtio | 4GB | | baseline |
| Laptop Intel iGPU | | 8GB | | |
| Desktop AMD dGPU | | 16GB | | |
| NVIDIA (MVP-2) | | | DEFERRED | needs MOK |

## Compatibility DB (SRS §11)
`testing/compatibility.csv`: app,version,runtime,host,result,log_link — start with 5 rows in M2/M3.
