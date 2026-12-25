#!/usr/bin/env bash
# Runs inside the image build (see Containerfile). Installs the Stack Forge OS
# look and checks that it is really there. Any failure stops the build.
set -euo pipefail
umask 022
export HOME=/tmp

SRC=/tmp/stackforge
THEME=org.stackforge.desktop

# Plain copy: new files get normal permissions, existing folders stay unchanged.
cp -r --no-preserve=mode,ownership "$SRC/files/." /

# System name. ID and VERSION_ID stay as they are: the ISO builder, dnf and
# update tools need them to recognise the Fedora base.
os_release=/usr/lib/os-release
set_os() {
  if grep -q "^$1=" "$os_release"; then
    sed -i "s|^$1=.*|$1=\"$2\"|" "$os_release"
  else
    echo "$1=\"$2\"" >> "$os_release"
  fi
}
set_os NAME "Stack Forge OS"
set_os PRETTY_NAME "Stack Forge OS"
set_os LOGO "stackforge-os"
set_os DEFAULT_HOSTNAME "stackforge"
set_os HOME_URL "https://github.com/suipebrandon/stack-forge-os"
set_os DOCUMENTATION_URL "https://github.com/suipebrandon/stack-forge-os"
set_os SUPPORT_URL "https://github.com/suipebrandon/stack-forge-os/issues"
set_os BUG_REPORT_URL "https://github.com/suipebrandon/stack-forge-os/issues"
grep -q '^ID=fedora$' "$os_release"

# Default desktop theme, wherever Fedora keeps its own default.
globals=(/etc/xdg/kdeglobals)
if [[ -d /usr/share/kde-settings ]]; then
  while IFS= read -r file; do globals+=("$file"); done \
    < <(find /usr/share/kde-settings -name kdeglobals)
fi
for file in "${globals[@]}"; do
  kwriteconfig6 --file "$file" --group KDE --key LookAndFeelPackage "$THEME"
  grep -q "^LookAndFeelPackage=$THEME" "$file"
done

# Replace the distribution logo in every icon theme. Panels saved before the
# branding, and apps that ask for the system logo, then show ours as well.
apps=/usr/share/icons/hicolor
replaced=0
while IFS= read -r -d '' old; do
  case "$old" in
    *.svg) new="$apps/scalable/apps/stackforge-os.svg" ;;
    *.png) new="$apps/256x256/apps/stackforge-os.png" ;;
    *) continue ;;
  esac
  rm -f "$old" # it may be a link to another icon
  cp "$new" "$old"
  replaced=$((replaced + 1))
done < <(find /usr/share/icons /usr/share/pixmaps \( -type f -o -type l \) \
  \( -name 'start-here*' -o -name 'fedora-logo*' -o -name 'distributor-logo*' \) -print0)
echo "Replaced $replaced distribution logo files"
[[ $replaced -gt 0 ]] || { echo "ERROR: no distribution logo found to replace" >&2; exit 1; }

if command -v gtk-update-icon-cache >/dev/null; then
  for theme in /usr/share/icons/*/; do
    if [[ -f "$theme/icon-theme.cache" || "$theme" == */hicolor/ ]]; then
      gtk-update-icon-cache --force --ignore-theme-index "$theme"
    fi
  done
fi

# The startup animation runs before the disk is opened, so it must be inside
# the initramfs. Rebuild it, and check that nothing needed for booting is lost.
kernels=(/usr/lib/modules/*)
[[ ${#kernels[@]} -eq 1 ]] || { echo "ERROR: expected one kernel, found ${#kernels[@]}" >&2; exit 1; }
kver=$(basename "${kernels[0]}")
initramfs="/usr/lib/modules/$kver/initramfs.img"
lsinitrd "$initramfs" > /tmp/before.txt
DRACUT_NO_XATTR=1 dracut --force --add plymouth "$initramfs" "$kver"
lsinitrd "$initramfs" > /tmp/after.txt
for needed in stackforge.script words.png plymouth/script.so plymouthd; do
  grep -q "$needed" /tmp/after.txt || { echo "ERROR: $needed missing from the initramfs" >&2; exit 1; }
done
for needed in ostree-prepare-root bootc; do
  if grep -q "$needed" /tmp/before.txt && ! grep -q "$needed" /tmp/after.txt; then
    echo "ERROR: the rebuilt initramfs lost $needed, so the system would not boot" >&2
    exit 1
  fi
done

rm -rf "$SRC" /tmp/before.txt /tmp/after.txt
echo "Stack Forge OS branding installed"
