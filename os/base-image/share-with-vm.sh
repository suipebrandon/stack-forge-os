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
command -v curl >/dev/null || fail "curl is not installed (sudo apt install curl)"

mkdir -p "$SHARE"
# Is a sharing window from an earlier run still open? Check before the long
# build: reuse it if it shares this folder, stop if another program has the port.
echo "$$-$(date +%s)" > "$SHARE/id"
OPEN=no
if [[ "$(curl -s --noproxy '*' --max-time 5 "http://127.0.0.1:$PORT/id")" == "$(<"$SHARE/id")" ]]; then
  OPEN=yes
elif (exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null; then
  fail "another program uses port $PORT. Show it with: ss -ltnp | grep $PORT"
fi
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

TEXT
if [[ $OPEN == yes ]]; then
  echo "The sharing window you opened earlier is still running. Leave it open until the VM says READY."
  exit 0
fi
echo "Leave this window open until the VM says READY, then press Ctrl+C here."
exec python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$SHARE"
