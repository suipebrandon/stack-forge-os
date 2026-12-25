#!/usr/bin/env bash
# Runs INSIDE the test VM. Fetches the image offered by share-with-vm.sh and
# installs it as the next version. The current version is kept for rollback.
set -euo pipefail

# A new name every time: bootc skips an update that has the same name as the
# last one, even when its contents are new.
FILE="/var/tmp/stackforge-$(date +%Y%m%d-%H%M%S).tar"
trap 'echo; echo "STOPPED: the update was not finished. Do not restart; send a screenshot."' ERR

rm -f /var/tmp/stackforge-*.tar   # copies left by an earlier attempt

echo "[1/3] Copying the update from your computer..."
curl --fail --output "$FILE" http://10.0.2.2:8000/stackforge-os.tar

echo "[2/3] Installing it. This can be quiet for several minutes..."
sudo bootc switch --transport oci-archive "$FILE"

echo "[3/3] Checking..."
sudo bootc status --format json | grep -Eq '"staged": *\{'
rm -f "$FILE"

trap - ERR
echo
echo "READY. Type this to restart:  systemctl reboot"
