#!/bin/sh
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
. "$ROOT/scripts/lib.sh"

KERNEL_DIR=
ADAPTER_ID="2001:3c05"
ASIX_CONFIG="CONFIG_USB_NET_AX8817X"

usage() {
  cat <<USAGE
Usage: $0 --kernel-dir DIR

Confirm that the prepared K1C kernel tree declares USB ID $ADAPTER_ID
in its ASIX driver source and exposes $ASIX_CONFIG in Kconfig.

  --kernel-dir DIR  Prepared Linux kernel source tree
  -h, --help        Show this help and exit

Exit 0 means support=declared. Exit 2 means support=unconfirmed.
USAGE
}

die() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --kernel-dir)
      [ "$#" -ge 2 ] || die "--kernel-dir requires a directory"
      KERNEL_DIR=$2
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      die "unknown argument: $1"
      ;;
  esac
done

[ -n "$KERNEL_DIR" ] || {
  usage >&2
  exit 2
}
[ -d "$KERNEL_DIR" ] || die "kernel tree directory not found: $KERNEL_DIR"

source_file=
for rel in drivers/net/usb/asix_devices.c drivers/net/usb/asix.c drivers/usb/net/asix.c; do
  file="$KERNEL_DIR/$rel"
  [ -f "$file" ] || continue
  if grep -Ei '0x2001[[:space:]]*,[[:space:]]*0x3c05' "$file" >/dev/null 2>&1; then
    source_file=$rel
    break
  fi
done

config_file=
for rel in drivers/net/usb/Kconfig drivers/usb/net/Kconfig; do
  file="$KERNEL_DIR/$rel"
  [ -f "$file" ] || continue
  if grep -Eq '^config[[:space:]]+USB_NET_AX8817X([[:space:]]|$)' "$file" >/dev/null 2>&1; then
    config_file=$rel
    break
  fi
done

if [ -n "$source_file" ] && [ -n "$config_file" ]; then
  cat <<RESULT
adapter=$ADAPTER_ID
driver=asix
config=$ASIX_CONFIG
support=declared
source_file=$source_file
config_file=$config_file
RESULT
  exit 0
fi

cat <<RESULT
adapter=$ADAPTER_ID
driver=asix
config=$ASIX_CONFIG
support=unconfirmed
source_file=${source_file:-}
config_file=${config_file:-}
RESULT
printf 'error: %s ASIX support is unconfirmed in %s\n' "$ADAPTER_ID" "$KERNEL_DIR" >&2
exit 2
