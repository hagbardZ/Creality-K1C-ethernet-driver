# Troubleshooting

> **Scope:** This document describes the **v0.1.3 local build-tools**
> workflow in the `main` branch, **not** the prebuilt v1.0.5 release.
> Installation directories, startup scripts and runtime policies differ.
> For the current prebuilt release use the [current v1.0.5 runtime guide](LATEST-RUNTIME.md).
>
These commands assume you are in the repository root on the Linux or WSL build machine unless the command uses `ssh "$PRINTER_HOST"`.

## `check-environment.sh` Fails

Check your private build config:

```sh
cat ../k1c-build.env
scripts/check-environment.sh --env ../k1c-build.env
```

Common fixes:

- Set `ARCH=mips`.
- Set `KERNEL_RELEASE=4.4.94`.
- Fix `KERNEL_DIR`.
- Fix `CROSS_COMPILE`.
- Prepare the kernel tree so it has `include/generated/utsrelease.h` and `include/generated/autoconf.h`. A top-level `Module.symvers` is required only where matching kernel symbol versioning requires it (`CONFIG_MODVERSIONS=y`).

## Kernel Tree Is `UNCONFIRMED`

Run:

```sh
. ../k1c-build.env
scripts/inspect-kernel-tree.sh --kernel-dir "$KERNEL_DIR"
```

`UNCONFIRMED` means one or more expected files or version markers were missing. Stop and inspect the tree before building. Do not assume generic Linux `4.4.94` is enough.

## Build Failed

Read the end of the build log:

```sh
tail -n 100 output/logs/build-modules.log
```

If the script says `expected built module missing`, the kernel build did not create one of the five required files.

## ASIX Support Is Unconfirmed

Run:

```sh
. ../k1c-build.env
scripts/check-asix-device-id.sh --kernel-dir "$KERNEL_DIR"
```

`support=unconfirmed` means the kernel tree does not declare USB ID `2001:3c05` or `CONFIG_USB_NET_AX8817X`. Use a tree that matches the adapter, or enable the ASIX driver in the kernel configuration before building. Do not install an `asix.ko` built from an unconfirmed tree.

## RTL8152 Support Is Unconfirmed

Run:

```sh
. ../k1c-build.env
scripts/check-realtek-device-id.sh --kernel-dir "$KERNEL_DIR"
```

`support=unconfirmed` means the kernel tree does not declare USB ID `0bda:8153` or `CONFIG_USB_RTL8152`. Use a tree with `drivers/net/usb/r8152.c`, or enable the Realtek driver in the kernel configuration before building. Do not install an `r8152.ko` built from an unconfirmed tree.

## Module Verification Failed

Check one module manually:

```sh
file output/modules/cdc_ncm.ko
modinfo output/modules/cdc_ncm.ko
readelf -h output/modules/cdc_ncm.ko
```

`modinfo` and `readelf` may not be installed on every build machine. If `vermagic` is wrong, rebuild with the correct source tree and configuration.

## SSH To The Printer Fails

The install scripts need root SSH access. First restore normal Wi-Fi SSH access:

```sh
ssh "$PRINTER_HOST"
```

Do not continue with upload or install until this works.

## Package Upload Failed

Confirm the package exists:

```sh
ls -lh output/package/k1c-usb-ethernet-local.tar.gz
sha256sum output/package/k1c-usb-ethernet-local.tar.gz
```

Then rerun:

```sh
scripts/deploy-to-printer.sh \
  --host "$PRINTER_HOST" \
  --package output/package/k1c-usb-ethernet-local.tar.gz
```

## Modules Do Not Load

Check the printer log and loaded modules:

```sh
ssh "$PRINTER_HOST" 'dmesg | tail -n 100'
ssh "$PRINTER_HOST" 'lsmod | grep -E "^(mii|usbnet|asix|cdc_ncm|r8152)"'
```

A load failure usually points to a source, compiler, `vermagic`, or dependency mismatch. A driver compiled directly into the kernel will not appear in `lsmod`; check `/sys/module/<name>` or `dmesg` instead.

## `usb0` Does Not Appear

Check the interface and recent kernel messages:

```sh
ssh "$PRINTER_HOST" 'ip link show usb0'
ssh "$PRINTER_HOST" 'dmesg | tail -n 100'
```

Also check the USB adapter, cable, and adapter chipset. The local build-tools workflow supports adapters handled by `cdc_ncm`, ASIX AX88772 adapters with USB ID `2001:3c05` handled by `asix`, and RTL8153 adapters with USB ID `0bda:8153` handled by `r8152`.

## `usb0` Has No IP Address

Check address and route state:

```sh
ssh "$PRINTER_HOST" 'ip addr show usb0'
ssh "$PRINTER_HOST" 'ip route show'
```

DHCP must be available on the Ethernet network. `runtime/start-usb-ethernet.sh` runs `udhcpc` on `usb0` when `udhcpc` is available.

## Ethernet Works But Routing Is Wrong

Check routes:

```sh
ssh "$PRINTER_HOST" 'ip route show'
```

With `KEEP_WIFI_FALLBACK=1`, `runtime/start-primary-ethernet.sh` skips replacing the default route when a Wi-Fi default route already exists.

With `KEEP_WIFI_FALLBACK=0`, `runtime/start-primary-ethernet.sh` may replace the default route with `usb0` after `usb0` has an IPv4 address.

## Printer Became Unreachable

If Wi-Fi SSH still works, disable automatic startup first:

```sh
scripts/disable-boot.sh --host "$PRINTER_HOST"
```

Then stop Ethernet manually:

```sh
ssh "$PRINTER_HOST" \
  '/usr/data/k1c-usb-ethernet-local/runtime/stop-usb-ethernet.sh'
```

Uninstall if needed:

```sh
scripts/uninstall-from-printer.sh --host "$PRINTER_HOST"
```

If no network path works, physical or serial recovery may be required.

## Collect A Diagnostic Report

Run:

```sh
scripts/collect-diagnostics.sh \
  --host "$PRINTER_HOST" \
  --out output/diagnostics
```

The report is saved as:

```text
output/diagnostics/printer-diagnostics.txt
```

Review the file for private IP addresses or host information before sharing it publicly.
