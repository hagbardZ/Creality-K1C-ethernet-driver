#!/bin/sh
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
MODULES=$(mktemp -d)
EXTRACT=$(mktemp -d)
trap 'rm -rf "$MODULES" "$EXTRACT"' EXIT HUP INT TERM
for name in mii.ko usbnet.ko asix.ko cdc_ncm.ko r8152.ko; do
  printf '\177ELF%s' "$name" >"$MODULES/$name"
done
python3 "$ROOT/tools/build-release-archives.py" --modules-dir "$MODULES" >/tmp/k1c-archive-modes.out
tar -tvf "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.3.tar.gz" | grep 'scripts/check-environment.sh' | grep 'rwx' >/dev/null
tar -tvf "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.3.tar.gz" | grep 'package/install.sh' | grep 'rwx' >/dev/null
tar -tvf "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.3.tar.gz" | grep 'package/S46usb_ethernet_primary' | grep 'rwx' >/dev/null
tar -xzf "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.3.tar.gz" -C "$EXTRACT"
cd "$EXTRACT/creality-k1c-ethernet-driver-v0.1.3/package"
sha256sum -c module-hashes.sha256 >/dev/null
sha256sum -c SHA256SUMS >/dev/null
sh -n install.sh
sh -n S46usb_ethernet_primary
grep -q -- 'VERSION=0.1.3' install.sh
grep -q -- '--enable-boot' install.sh
grep -q -- '2001:3c05|0bda:8153|0b95:1790' S46usb_ethernet_primary
python3 - "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.3.zip" <<'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as zf:
    names = sorted(zf.namelist())
    assert any(n.endswith("scripts/check-environment.sh") for n in names)
    for module in ("mii.ko", "usbnet.ko", "asix.ko", "cdc_ncm.ko", "r8152.ko"):
        assert any(n.endswith("/package/modules/" + module) for n in names)
    assert any(n.endswith("/package/module-hashes.sha256") for n in names)
    assert any(n.endswith("/package/package-manifest.txt") for n in names)
    assert any(n.endswith("/package/SHA256SUMS") for n in names)
    assert any(n.endswith("/package/install.sh") for n in names)
    assert any(n.endswith("/package/S46usb_ethernet_primary") for n in names)
    assert not any("/dist/" in n for n in names)
    assert not any("/.github/maintainers/" in n for n in names)
PY
echo "archive modes=pass"
