# Full Build Information

## Scope

This document records the complete `v0.1.5` local build-tools workflow in this repository. It covers the external inputs, kernel gates, adapter declarations, build commands, verification results, module hashes and release-archive layout.

This is not the immutable prebuilt v1.0.5 runtime lineage. The v1.0.5 release was qualified on USB ID `0b95:1790`; the `v0.1.5` build tools add local-build support for USB IDs `2001:3c05` and `0bda:8153`. The ASIX `asix.ko` module was later copied to a printer by the user and reported as bringing the USB Ethernet adapter up and working; the supplied log identifies the adapter as `ASIX AX88772 USB 2.0 Ethernet` and shows `link up, 100Mbps, full-duplex`. That log does not include the USB vendor/product ID. RTL8152 support remains source-declared and build-verified only.

## Build Identity

| Field | Value |
| --- | --- |
| Version | `0.1.5` |
| Kernel release | `4.4.94` |
| Architecture | `mips` |
| ELF class | 32-bit LSB relocatable |
| ISA | MIPS32 rel2 |
| Vermagic | `4.4.94 SMP preempt mod_unload MIPS32_R2 32BIT` |
| Built UTC | `2026-11-27T13:23:14Z` |
| Modules | `mii.ko`, `usbnet.ko`, `asix.ko`, `cdc_ncm.ko`, `r8152.ko` |
| Load order | `mii` → `usbnet` → `asix` → `cdc_ncm` → `r8152` |
| Unload order | reverse of load order |

## External Inputs

The repository does not contain a kernel tree, SDK, compiler, firmware blob or private build path. These must be supplied by the builder outside the repository:

- A prepared, compatible K1C kernel tree for Linux `4.4.94`, including generated headers and any symbol-version data required by that tree.
- An Ingenic MIPS cross-toolchain whose `${CROSS_COMPILE}gcc -dumpmachine` result visibly mentions MIPS.
- Host tools: `sh`, `make`, `find`, `sed`, `awk`, `grep`, `sort`, `sha256sum`, `file`; optional `modinfo` and `readelf` for verification.

The matching Ingenic kernel source archive can be downloaded directly from the Ingenic FTP server:

```text
ftp://ftp.ingenic.com.cn/DevSupport/X2000/X2000/01_SW/07_kernel4.4.94_x2000-sdk_v8.0-20220125/01_ingenic-linux-kernel4.4.94-x2000_v12-v8.0-20220125/ingenic-linux-kernel4.4.94-x2000_v12-v8.0-20220125.tar.bz2
```

FTP user: `ingenic_public`; FTP password: `BFdg2f9B12`. Ingenic documents these credentials at <https://forum.ingenic.com/official-docs/id-802.html?utm_source=chatgpt.com>. See [source acquisition](docs/SOURCE-ACQUISITION.md) for the Baidu Pan alternative and archive checks. Do not commit or upload the downloaded SDK, kernel tree or toolchain copy.

Recorded toolchain identity from the successful local build:

```text
mips-linux-gnu-gcc (Ingenic Linux-Release5.0.2-Default(xburst2(fp64)+glibc2.29) 2021.09-06 11:15:35) 7.2.0
```

The original vendor source acquisition attempt was blocked by a CAPTCHA response with error number `105`. No bypass was attempted. No public mirror was adopted. Do not commit or upload any SDK, kernel tree or toolchain copy.

## Required Kconfig Gates

| Symbol | Required value | Purpose |
| --- | --- | --- |
| `CONFIG_MII` | `m` | MII hardware support library |
| `CONFIG_USB_USBNET` | `m` | USB network driver framework |
| `CONFIG_USB_NET_AX8817X` | `m` | ASIX AX8817X USB Ethernet driver |
| `CONFIG_USB_NET_CDC_NCM` | `m` | USB CDC NCM host driver |
| `CONFIG_USB_RTL8152` | `m` | Realtek RTL8152/RTL8153 USB Ethernet driver |

## Adapter Declarations

| USB ID | Driver | Kconfig gate | Declaration check |
| --- | --- | --- | --- |
| `2001:3c05` | `asix` | `CONFIG_USB_NET_AX8817X` | `scripts/check-asix-device-id.sh` reports `support=declared` |
| `0bda:8153` | `r8152` | `CONFIG_USB_RTL8152` | `scripts/check-realtek-device-id.sh` reports `support=declared`, accepting direct pair or `VENDOR_ID_REALTEK` macro form |

The checker result is a static source/Kconfig declaration check. For ASIX, the user separately reported a physical printer test: `asix.ko` was copied to the printer and the USB Ethernet adapter came up and worked. The supplied kernel log was:

```text
[26278.447986] asix 1-1.2.1:1.0 eth0: register 'asix' at usb-13500000.otg_new-1.2.1, ASIX AX88772 USB 2.0 Ethernet, <MAC redacted>
[26278.466127] usbcore: registered new interface driver asix
[27742.840487] asix 1-1.2.1:1.0 eth0: link up, 100Mbps, full-duplex, lpa 0xC5E1
```

No equivalent physical report exists for RTL8152.

## Build Environment

Create the private environment file outside the repository:

```sh
cp config/build.env.example ../k1c-build.env
```

Use these values, replacing placeholders with local paths:

```sh
ARCH=mips
KERNEL_RELEASE=4.4.94
KERNEL_DIR=<path/to/prepared/kernel/tree>
CROSS_COMPILE=<path/to/toolchain/bin/mips-linux-gnu->
OUTPUT_DIR=output/modules
BUILD_LOG_DIR=output/logs
```

`CROSS_COMPILE` is a prefix, not a directory by itself. Do not commit `../k1c-build.env`.

## Build Procedure

Run from the repository root:

```sh
scripts/inspect-kernel-tree.sh --kernel-dir "$KERNEL_DIR"
scripts/check-asix-device-id.sh --kernel-dir "$KERNEL_DIR"
scripts/check-realtek-device-id.sh --kernel-dir "$KERNEL_DIR"
scripts/check-environment.sh --env ../k1c-build.env
scripts/build-modules.sh --env ../k1c-build.env
scripts/verify-modules.sh --modules-dir output/modules
scripts/package-local-build.sh --modules-dir output/modules --out output/package
python3 tools/build-release-archives.py --modules-dir output/modules
```

`scripts/prepare-kernel.sh` intentionally refuses to download or prepare a kernel tree. Preparation remains an explicit user action.

Successful build outputs are recorded in:

```text
output/modules/mii.ko
output/modules/usbnet.ko
output/modules/asix.ko
output/modules/cdc_ncm.ko
output/modules/r8152.ko
output/modules/build-metadata.txt
output/modules/SHA256SUMS
output/logs/build-modules.log
output/verify/
```

The full `make` output is in `output/logs/build-modules.log`. Verification artifacts in `output/verify/` include `file`, `modinfo` and `readelf` reports with host paths redacted.

## Module Details

| Module | Description | Dependencies | SHA-256 |
| --- | --- | --- | --- |
| `mii.ko` | MII hardware support library | none | `30af4123cb4cacc8df01cf7050f1e272647bcc5aedfcad6fa77203978e76b136` |
| `usbnet.ko` | USB network driver framework | `mii` | `f72155b4616361c8831ef7e2240f1e17a5a447121d87e30abf9cca6e5bb6a77c` |
| `asix.ko` | ASIX AX8817X USB 2.0 Ethernet devices | `mii`, `usbnet` | `45a3b495bfd1ae9c1e5d41b2d21cb9922bd16e322bac482e4739f85d52904b26` |
| `cdc_ncm.ko` | USB CDC NCM host driver | `usbnet` | `6e1623592dbb85cf3dcc0d898a85a01160d4a20cb8ef65adeff6afe06493d432` |
| `r8152.ko` | Realtek RTL8152/RTL8153 USB Ethernet adapters | `mii` | `99a3701361f199ce0320a9b13e3d31f6d0a58c0e8da782674245f86aab5f665e` |

All five modules are ELF 32-bit MIPS32 rel2 relocatable objects, are not stripped, and report the vermagic shown in the build identity table.

The ASIX module declares USB ID `2001:3c05`. The RTL8152 module declares USB ID `0bda:8153`. The CDC-NCM module is retained for the existing qualified v1.0.5 adapter lineage.

## Release Archive Layout

`tools/build-release-archives.py` creates deterministic archives with fixed timestamps and stable ownership fields. It bundles the source tree and a generated `package/` payload that mirrors the v1.0.5 runtime layout:

```text
creality-k1c-ethernet-driver-v0.1.5/install.sh
creality-k1c-ethernet-driver-v0.1.5/package/modules/mii.ko
creality-k1c-ethernet-driver-v0.1.5/package/modules/usbnet.ko
creality-k1c-ethernet-driver-v0.1.5/package/modules/asix.ko
creality-k1c-ethernet-driver-v0.1.5/package/modules/cdc_ncm.ko
creality-k1c-ethernet-driver-v0.1.5/package/modules/r8152.ko
creality-k1c-ethernet-driver-v0.1.5/package/install.sh
creality-k1c-ethernet-driver-v0.1.5/package/S46usb_ethernet_primary
creality-k1c-ethernet-driver-v0.1.5/package/module-hashes.sha256
creality-k1c-ethernet-driver-v0.1.5/package/package-manifest.txt
creality-k1c-ethernet-driver-v0.1.5/package/README.md
creality-k1c-ethernet-driver-v0.1.5/package/SHA256SUMS
creality-k1c-ethernet-driver-v0.1.5/package/<runtime scripts>
creality-k1c-ethernet-driver-v0.1.5/package/config.conf.example
```

Generated payloads are written under `package-work/` and are never committed. `output/`, `package-work/`, `dist/` and SDK/kernel/toolchain directories are excluded from the source-file set.

The generated archive-root `install.sh` is a full v1.0.5-style installer that installs the `package/` payload directly. It mirrors the v1.0.5 safety model: it checks Linux 4.4.94, verifies both checksum files, refuses an existing destination and installs to `/usr/data/k1c-usb-ethernet-local` by default. Boot integration is opt-in via `--enable-boot` and only allowed with the default destination. `package/install.sh` remains directly runnable.

Check the finished archives from the repository root:

```sh
sha256sum -c dist/SHA256SUMS
```

Check the bundled package payload after extracting either archive:

```sh
cd creality-k1c-ethernet-driver-v0.1.5/package
sha256sum -c module-hashes.sha256
sha256sum -c SHA256SUMS
```

## Verification And Limitations

The following checks are available in this repository:

```sh
for f in scripts/*.sh runtime/*.sh tests/*.sh; do sh -n "$f" || exit 1; done
sh tests/run-all.sh
python3 tools/scan-release.py .
```

The checks cover shell syntax, deterministic archives, archive modes, bundled module hashes, package layout, refusal of fake modules, privacy scanning and exclusion of private network identifiers.

Limitations:

- ASIX has a user-reported physical printer test with link up at 100 Mbps full duplex, but the log does not include the USB vendor/product ID.
- No physical field test was reported for RTL8152 or USB ID `0bda:8153`.
- No public mirror or SDK archive was verified for this build.
- RTL8152 verification is static/build-time only.
- The immutable v1.0.5 qualification applies only to its own release assets and USB ID `0b95:1790`.

For workflows and installation details, see [BUILD](docs/BUILD.md), [VERIFY](docs/VERIFY.md), [PACKAGE](docs/PACKAGE.md), [INSTALL](docs/INSTALL.md) and [LATEST-RUNTIME](docs/LATEST-RUNTIME.md).
