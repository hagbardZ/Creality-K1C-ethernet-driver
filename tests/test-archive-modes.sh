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
tar -tvf "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.5.tar.gz" | grep 'scripts/check-environment.sh' | grep 'rwx' >/dev/null
tar -tvf "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.5.tar.gz" | grep 'rwx.*creality-k1c-ethernet-driver-v0.1.5/install.sh$' >/dev/null
tar -tvf "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.5.tar.gz" | grep 'package/install.sh' | grep 'rwx' >/dev/null
tar -tvf "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.5.tar.gz" | grep 'package/S46usb_ethernet_primary' | grep 'rwx' >/dev/null
tar -xzf "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.5.tar.gz" -C "$EXTRACT"
cd "$EXTRACT/creality-k1c-ethernet-driver-v0.1.5"
sh -n install.sh
grep -q -- 'VERSION=0.1.5' install.sh
grep -q -- 'EXPECTED_KERNEL=4.4.94' install.sh
grep -q -- 'DEFAULT_INSTALL_DIR=/usr/data/k1c-usb-ethernet-local' install.sh
grep -q -- 'BOOT_HOOK="${BOOT_HOOK:-/etc/init.d/usb_ethernet_primary}"' install.sh
grep -q -- 'PACKAGE_DIR="$SCRIPT_DIR/package"' install.sh
grep -q -- '--enable-boot' install.sh
grep -q -- 'module-hashes.sha256' install.sh
grep -q -- 'SHA256SUMS' install.sh
! grep -q -- 'PACKAGE_INSTALLER=' install.sh
! grep -q -- 'exec sh "$PACKAGE_INSTALLER" "$@"' install.sh
cd package
sha256sum -c module-hashes.sha256 >/dev/null
sha256sum -c SHA256SUMS >/dev/null
sh -n install.sh
sh -n S46usb_ethernet_primary
grep -q -- 'VERSION=0.1.5' install.sh
grep -q -- '--enable-boot' install.sh
grep -q -- '2001:3c05|0bda:8153|0b95:1790' S46usb_ethernet_primary
python3 - "$ROOT/dist/creality-k1c-ethernet-driver-v0.1.5.zip" <<'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as zf:
    names = sorted(zf.namelist())
    root_installer = "creality-k1c-ethernet-driver-v0.1.5/install.sh"
    assert root_installer in names
    assert (zf.getinfo(root_installer).external_attr >> 16) & 0o111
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
