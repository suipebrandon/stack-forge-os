# Building and testing the ISO

## 1. Set up Ubuntu (once)

```bash
sudo apt update
sudo apt install -y podman qemu-system-x86 qemu-utils ovmf virt-manager \
  libvirt-daemon-system flatpak git cpu-checker \
  python3-pytest python3-jsonschema python3-yaml
sudo usermod -aG kvm,libvirt $USER    # then log out and back in
```

Keep about 60 GB free.

## 2. Build

```bash
bash os/base-image/build.sh
```

It asks for your password because the ISO builder needs root. The result is `os/base-image/output/stackforge-mvp1.iso`.

### Ubuntu 26.04: allow the ISO builder to mount

Ubuntu 26.04 restricts the `bwrap` sandbox tool with an AppArmor profile, even inside the build container. The build then fails with `mount: /run/osbuild/tree/dev: permission denied`.

Turn that one profile off for the build only, then back on. Close Flatpak and other sandboxed apps first: while it is off they lose this protection or may not start.

```bash
sudo apparmor_parser -R /etc/apparmor.d/bwrap-userns-restrict   # off
bash os/base-image/build.sh 2>&1 | tee ~/stackforge-build.log
sudo apparmor_parser -r /etc/apparmor.d/bwrap-userns-restrict   # on again
sudo aa-status | grep bwrap                                     # should list bwrap and unpriv_bwrap
```

Restarting the computer also turns it back on. To avoid this step, let GitHub Actions build the ISO: it uses Ubuntu 24.04.

The builder keeps its downloads in two Podman volumes. To free that space: `sudo podman volume rm stackforge-iso-store stackforge-iso-rpmmd`.

## 3. Test in a virtual machine

Run these from `os/base-image/output`:

```bash
cp /usr/share/OVMF/OVMF_VARS_4M.fd vars.fd
qemu-img create -f qcow2 test-disk.qcow2 40G

qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 6144 \
  -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
  -drive if=pflash,format=raw,file=vars.fd \
  -drive if=virtio,format=qcow2,file=test-disk.qcow2 \
  -device virtio-vga -nic user,model=virtio-net-pci \
  -cdrom stackforge-mvp1.iso
```

This uses UEFI and a blank virtual disk, so your real disks are not involved. The installer must **ask** for a disk and a user. After installing, close the VM and run the same command without the `-cdrom` line.

## 4. Update the VM without a new ISO

For design and package changes there is no need to download an ISO again. On your computer:

```bash
bash os/base-image/share-with-vm.sh
```

Then follow the commands it prints, inside the VM. The old version stays available: choose the second entry in the start menu, or run `sudo bootc rollback`.

An account created before the branding keeps its old panel. Choose System Settings > Colors & Themes > Global Theme > Stack Forge OS and tick the desktop layout option, or create a new user.

## Changing the artwork

Edit `os/branding/make_art.py`, then run it. It redraws the wallpaper, startup pictures and icons in `os/base-image/files/`.

## Safety

- The ISO type we use installs unattended by default and erases the first disk it finds. `config.toml` makes it interactive. Do not remove that kickstart.
- Do not install on a real PC until T-001 to T-004 in `testing/TESTPLAN.md` pass. Back up first.

## If the build fails

Send Claude the last 50 lines of output, starting at the first error.
