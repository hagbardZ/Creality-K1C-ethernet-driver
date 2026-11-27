#!/bin/sh
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
. "$ROOT/scripts/lib.sh"

KERNEL_DIR=
ADAPTER_ID="0bda:8153"
REALTEK_CONFIG="CONFIG_USB_RTL8152"
ID_FORM=

usage() {
  cat <<USAGE
Usage: $0 --kernel-dir DIR

Confirm that the prepared K1C kernel tree declares USB ID $ADAPTER_ID
in its RTL8152 driver source and exposes $REALTEK_CONFIG in Kconfig.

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
for rel in drivers/net/usb/r8152.c drivers/usb/net/r8152.c; do
  file="$KERNEL_DIR/$rel"
  [ -f "$file" ] || continue
  if grep -Eiq '0x0bda[[:space:]]*,[[:space:]]*0x8153' "$file" >/dev/null 2>&1; then
    source_file=$rel
    ID_FORM=direct
    break
  fi
  if grep -Eiq '(VENDOR_ID_REALTEK.*0x8153|0x8153.*VENDOR_ID_REALTEK)' "$file" >/dev/null 2>&1 &&
     grep -Eiq '^[[:space:]]*#define[[:space:]]+VENDOR_ID_REALTEK[[:space:]]+0x0bda' "$file" >/dev/null 2>&1; then
    source_file=$rel
    ID_FORM=macro
    break
  fi
done

config_file=
for rel in drivers/net/usb/Kconfig drivers/usb/net/Kconfig; do
  file="$KERNEL_DIR/$rel"
  [ -f "$file" ] || continue
  if grep -Eq '^config[[:space:]]+USB_RTL8152([[:space:]]|$)' "$file" >/dev/null 2>&1; then
    config_file=$rel
    break
  fi
done

if [ -n "$source_file" ] && [ -n "$config_file" ]; then
  cat <<RESULT
adapter=$ADAPTER_ID
driver=r8152
config=$REALTEK_CONFIG
support=declared
source_file=$source_file
config_file=$config_file
id_form=$ID_FORM
RESULT
  exit 0
fi

cat <<RESULT
adapter=$ADAPTER_ID
driver=r8152
config=$REALTEK_CONFIG
support=unconfirmed
source_file=${source_file:-}
config_file=${config_file:-}
id_form=${ID_FORM:-}
RESULT
printf 'error: %s RTL8152 support is unconfirmed in %s\n' "$ADAPTER_ID" "$KERNEL_DIR" >&2
exit 2
