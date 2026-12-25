#!/usr/bin/env bash
# Build the Stack Forge OS installer ISO. Runs on Linux (tested target: Ubuntu)
# and in GitHub Actions. Any failure stops the script with a non-zero exit code.
#
# Usage: bash os/base-image/build.sh
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

IMAGE="localhost/stackforge-mvp1:dev"
BUILDER="quay.io/centos-bootc/bootc-image-builder:latest"
OUT="output"
ISO_NAME="stackforge-mvp1.iso"

fail() { echo "ERROR: $*" >&2; exit 1; }

command -v podman >/dev/null || fail "podman is not installed (sudo apt install podman)"
[[ "$(uname -m)" == "x86_64" ]] || fail "only x86_64 builds are supported in MVP-1"
getent hosts mirrors.fedoraproject.org >/dev/null \
  || fail "cannot look up mirrors.fedoraproject.org: check your internet connection or DNS"

# Ubuntu 26.04 loads an AppArmor profile that also restricts the ISO builder's
# sandbox and makes it fail with "mount: ... permission denied". Stop early and
# explain: this script never changes your security settings itself.
if sudo grep -qs '^unpriv_bwrap .*(enforce)' /sys/kernel/security/apparmor/profiles; then
  fail "the AppArmor profile bwrap-userns-restrict blocks the ISO builder. See 'Ubuntu 26.04' in os/base-image/README.md"
fi

# Both containers use this computer's own network (--network=host). Podman's
# separate container network can lose DNS because of a firewall, VPN or Docker.
mkdir -p "$OUT"
# Remove earlier results so an old ISO can never be mistaken for a new one.
sudo rm -rf "${OUT:?}/bootiso"
rm -f "${OUT:?}/${ISO_NAME:?}" "${OUT:?}/SHA256SUMS"

echo "[1/3] Building the OS image..."
sudo podman build --network=host --pull=newer \
  --build-context project=../.. -t "$IMAGE" -f Containerfile .

echo "[2/3] Building the installer ISO (this can take a while)..."
sudo podman run --rm --privileged --network=host --pull=newer \
  --security-opt label=type:unconfined_t \
  -v "$PWD/config.toml:/config.toml:ro" \
  -v "$PWD/$OUT:/output" \
  -v /var/lib/containers/storage:/var/lib/containers/storage \
  -v stackforge-iso-store:/store \
  -v stackforge-iso-rpmmd:/rpmmd \
  "$BUILDER" \
  --type anaconda-iso --rootfs btrfs --config /config.toml \
  --chown "$(id -u):$(id -g)" \
  "$IMAGE"

echo "[3/3] Collecting the ISO..."
[[ -s "$OUT/bootiso/install.iso" ]] || fail "the builder finished but produced no ISO"
mv "$OUT/bootiso/install.iso" "$OUT/$ISO_NAME"
(cd "$OUT" && sha256sum "$ISO_NAME" > SHA256SUMS)

ls -lh "$OUT/$ISO_NAME"
echo "DONE: $PWD/$OUT/$ISO_NAME"
echo "Test it in a virtual machine first: see os/base-image/README.md"
