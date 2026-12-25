#!/usr/bin/env bash
# Update an installed test VM without building or downloading a new ISO.
# Builds the OS image on this computer and offers it to the VM.
#
# Usage: bash os/base-image/share-with-vm.sh
# Only programs on this computer, including its QEMU VMs, can reach it.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
IMAGE="localhost/stackforge-mvp1:dev"
SHARE="output/share"
FILE="stackforge-os.tar"
PORT=8000

fail() { echo "ERROR: $*" >&2; exit 1; }
command -v podman >/dev/null || fail "podman is not installed (sudo apt install podman)"
command -v python3 >/dev/null || fail "python3 is not installed"

mkdir -p "$SHARE"
echo "[1/2] Building the OS image..."
sudo podman build --network=host --pull=missing \
  --build-context project=../.. -t "$IMAGE" -f Containerfile .

echo "[2/2] Saving it (several GB, no download)..."
sudo rm -f "${SHARE:?}/${FILE:?}"
sudo podman save --format oci-archive -o "$SHARE/$FILE" "$IMAGE"
sudo chown "$(id -u):$(id -g)" "$SHARE/$FILE"

cp vm-update.sh "$SHARE/u"

cat <<TEXT

Ready. In the VM, open Konsole and type these two lines:

  curl -O 10.0.2.2:$PORT/u
  bash u

Leave this window open until the VM says READY, then press Ctrl+C here.
TEXT
exec python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$SHARE"
