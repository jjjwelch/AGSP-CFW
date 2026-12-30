#!/bin/bash
# Build a firmware image: tools/build.sh <base .img> <output .img>
# Unpacks the base image's root filesystem, applies overlay/, tools/remove.txt and the RetroArch patches, repacks it.
# Only the rootfs partition changes; bootloader, kernel, device tree and data partition stay byte-identical.
# Needs root, squashfs-tools and gcc-arm-linux-gnueabihf.
set -euo pipefail
[ $# = 2 ] || { echo "usage: $0 <base.img> <out.img>"; exit 1; }
R=$(cd "$(dirname "$0")/.." && pwd); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
START=11264; SECTORS=151552; MAX=$((SECTORS*512))
dd if="$1" of="$W/old.sqsh" bs=512 skip=$START count=$SECTORS status=none
unsquashfs -q -n -d "$W/root" "$W/old.sqsh" >/dev/null
( cd "$R/overlay" && find . -type f -print0 | while IFS= read -r -d '' f; do install -D -o0 -g0 -m 755 "$f" "$W/root/$f"; done )
chmod 644 "$W/root/lib/udev/rules.d/61-sd-cards-auto-mount.rules" "$W/root/usr/lib/agsp/common.sh"
grep -v '^#' "$R/tools/remove.txt" | while read -r f; do [ -n "$f" ] && { [ -e "$W/root/$f" ] || { echo "missing: $f"; exit 1; }; rm -r "$W/root/$f"; }; done
python3 "$R/retroarch-patches/apply.py" "$W/root/usr/bin/retroarch" "$W/ra" && install -m 755 "$W/ra" "$W/root/usr/bin/retroarch"
mksquashfs "$W/root" "$W/new.sqsh" -comp gzip -b 128K -no-xattrs -all-root -noappend -no-progress -quiet >/dev/null
S=$(stat -c %s "$W/new.sqsh"); echo "rootfs $S of $MAX bytes"; [ "$S" -le "$MAX" ] || { echo "too big"; exit 1; }
truncate -s $MAX "$W/new.sqsh"
cp --no-preserve=mode "$1" "$2"; dd if="$W/new.sqsh" of="$2" bs=512 seek=$START conv=notrunc status=none
sha256sum "$2"
