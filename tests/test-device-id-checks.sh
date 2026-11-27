#!/bin/sh
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

mkdir -p "$tmp/asix/drivers/net/usb"
printf '%s\n' 'USB_DEVICE (0x2001, 0x3c05)' >"$tmp/asix/drivers/net/usb/asix_devices.c"
printf '%s\n' 'config USB_NET_AX8817X' >"$tmp/asix/drivers/net/usb/Kconfig"
asix_out=$("$ROOT/scripts/check-asix-device-id.sh" --kernel-dir "$tmp/asix")
printf '%s\n' "$asix_out" | grep '^support=declared$' >/dev/null
printf '%s\n' "$asix_out" | grep '^source_file=drivers/net/usb/asix_devices.c$' >/dev/null

mkdir -p "$tmp/rtl/drivers/net/usb"
printf '%s\n' '#define VENDOR_ID_REALTEK 0x0bda' >"$tmp/rtl/drivers/net/usb/r8152.c"
printf '%s\n' 'REALTEK_USB_DEVICE(VENDOR_ID_REALTEK, 0x8153)' >>"$tmp/rtl/drivers/net/usb/r8152.c"
printf '%s\n' 'config USB_RTL8152' >"$tmp/rtl/drivers/net/usb/Kconfig"
rtl_out=$("$ROOT/scripts/check-realtek-device-id.sh" --kernel-dir "$tmp/rtl")
printf '%s\n' "$rtl_out" | grep '^support=declared$' >/dev/null
printf '%s\n' "$rtl_out" | grep '^id_form=macro$' >/dev/null

mkdir -p "$tmp/rtl-direct/drivers/net/usb"
printf '%s\n' 'USB_DEVICE(0x0bda, 0x8153)' >"$tmp/rtl-direct/drivers/net/usb/r8152.c"
printf '%s\n' 'config USB_RTL8152' >"$tmp/rtl-direct/drivers/net/usb/Kconfig"
rtl_direct_out=$("$ROOT/scripts/check-realtek-device-id.sh" --kernel-dir "$tmp/rtl-direct")
printf '%s\n' "$rtl_direct_out" | grep '^support=declared$' >/dev/null
printf '%s\n' "$rtl_direct_out" | grep '^id_form=direct$' >/dev/null

mkdir -p "$tmp/rtl-no-config/drivers/net/usb"
printf '%s\n' 'REALTEK_USB_DEVICE(VENDOR_ID_REALTEK, 0x8153)' >"$tmp/rtl-no-config/drivers/net/usb/r8152.c"
printf '%s\n' '#define VENDOR_ID_REALTEK 0x0bda' >>"$tmp/rtl-no-config/drivers/net/usb/r8152.c"
printf '%s\n' '# no RTL8152 config' >"$tmp/rtl-no-config/drivers/net/usb/Kconfig"
if "$ROOT/scripts/check-realtek-device-id.sh" --kernel-dir "$tmp/rtl-no-config" >"$tmp/rtl-no-config.out" 2>&1; then
  echo "RTL8152 check unexpectedly passed without Kconfig support"
  exit 1
fi
grep '^support=unconfirmed$' "$tmp/rtl-no-config.out" >/dev/null

echo "device id checks=pass"
