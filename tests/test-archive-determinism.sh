#!/bin/sh
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
MODULES=$(mktemp -d)
trap 'rm -rf "$MODULES"' EXIT HUP INT TERM
for name in mii.ko usbnet.ko asix.ko cdc_ncm.ko r8152.ko; do
  printf '\177ELF%s' "$name" >"$MODULES/$name"
done
python3 "$ROOT/tools/build-release-archives.py" --modules-dir "$MODULES" >/tmp/k1c-archive-1.out
first=$(sha256sum "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.5.tar.gz" "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.5.zip")
python3 "$ROOT/tools/build-release-archives.py" --modules-dir "$MODULES" >/tmp/k1c-archive-2.out
second=$(sha256sum "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.5.tar.gz" "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.5.zip")
[ "$first" = "$second" ] || { echo "archive hashes changed"; exit 1; }
python3 "$ROOT/tools/scan-release.py" "$ROOT"
echo "archive determinism=pass"
