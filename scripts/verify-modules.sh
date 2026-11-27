#!/bin/sh
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
. "$ROOT/scripts/lib.sh"

MODULES_DIR=output/modules
KERNEL_RELEASE=4.4.94
REPORT_DIR=output/verify
usage() {
  cat <<'EOF'
Verify locally built kernel modules.

Usage:
  scripts/verify-modules.sh --modules-dir output/modules --kernel-release 4.4.94

Options:
  --modules-dir DIR       Directory containing mii.ko, usbnet.ko, asix.ko, cdc_ncm.ko, r8152.ko.
  --kernel-release REL    Expected kernel release. Default: 4.4.94.
  --report-dir DIR        Report directory. Default: output/verify.

Reports:
  file, modinfo when available, readelf when available, SHA256SUMS, and
  dependency-order.txt.

Safety:
  Rejects missing modules, extra .ko files, and obvious metadata mismatches.
EOF
}
while [ "$#" -gt 0 ]; do
  case "$1" in
    --modules-dir) MODULES_DIR=${2:-}; shift 2 ;;
    --kernel-release) KERNEL_RELEASE=${2:-}; shift 2 ;;
    --report-dir) REPORT_DIR=${2:-}; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
done

[ -d "$MODULES_DIR" ] || die "modules dir not found: $MODULES_DIR"
mkdir -p "$REPORT_DIR"

for module in $(expected_modules); do
  [ -f "$MODULES_DIR/$module" ] || die "missing expected module: $module"
done

extras=
for path in "$MODULES_DIR"/*.ko; do
  [ -f "$path" ] || continue
  name=${path##*/}
  keep=no
  for expected in $(expected_modules); do
    [ "$name" = "$expected" ] && keep=yes
  done
  [ "$keep" = yes ] || extras="$extras $name"
done
[ -z "$extras" ] || die "unexpected module(s):$extras"

for module in $(expected_modules); do
  file "$MODULES_DIR/$module" | tee "$REPORT_DIR/$module.file.txt" >/dev/null
  if ! file "$MODULES_DIR/$module" | grep -Ei 'ELF|relocatable|kernel module' >/dev/null; then
    die "$module does not look like an ELF/kernel module"
  fi
  if command -v modinfo >/dev/null 2>&1; then
    raw="$REPORT_DIR/$module.modinfo.raw"
    modinfo "$MODULES_DIR/$module" >"$raw" || die "modinfo failed for $module"
    sed -E 's#^(filename:[[:space:]]*).*#\1<redacted>#' "$raw" >"$REPORT_DIR/$module.modinfo.txt"
    rm -f "$raw"
    if grep '^vermagic:' "$REPORT_DIR/$module.modinfo.txt" >/dev/null 2>&1; then
      grep '^vermagic:' "$REPORT_DIR/$module.modinfo.txt" | grep "$KERNEL_RELEASE" >/dev/null 2>&1 || die "$module vermagic does not include $KERNEL_RELEASE"
    fi
  fi
  if command -v readelf >/dev/null 2>&1; then
    readelf -h "$MODULES_DIR/$module" >"$REPORT_DIR/$module.readelf.txt" || die "readelf failed for $module"
  fi
done

: >"$REPORT_DIR/SHA256SUMS"
for module in $(expected_modules); do
  sha256sum "$MODULES_DIR/$module" >>"$REPORT_DIR/SHA256SUMS"
done
: >"$REPORT_DIR/dependency-order.txt"
for name in $(expected_module_names); do
  printf '%s\n' "$name" >>"$REPORT_DIR/dependency-order.txt"
done
reject_private_text "$REPORT_DIR"
note "module verification ok"
