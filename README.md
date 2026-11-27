# Creality K1C USB Ethernet Driver

Unofficial USB Ethernet driver/runtime for the **2023-generation Creality K1C**, Linux `4.4.94`, MIPS32_R2, with locally built support for ASIX AX88772 and RTL8153 USB Ethernet adapters. **The 2025 K1C revision and other kernel/adapter combinations are not qualified.**

## Latest release: v0.1.5

**[Download v0.1.5 — TAR, ZIP and SHA256SUMS](https://github.com/hagbardZ/Creality-K1C-ethernet-driver/releases/tag/v0.1.5)**

Release assets:

- `creality-k1c-ethernet-driver-v0.1.5.tar.gz` — SHA-256 `2af23dfa993eb61b60561d63900627dc265a680942b0b8a38e7c834d525577a8`
- `creality-k1c-ethernet-driver-v0.1.5.zip` — SHA-256 `7c1e9b6ec2ee1e1b636d0849bb42e376f6f1c200037f70d07c5f52dece8d9640`

No SDK or compiler is required to install the released runtime. To rebuild the kernel modules from source, a compatible external Creality/Ingenic kernel tree and MIPS cross-toolchain are required.

The matching kernel source archive is available from Ingenic FTP at
<ftp://ftp.ingenic.com.cn/DevSupport/X2000/X2000/01_SW/07_kernel4.4.94_x2000-sdk_v8.0-20220125/01_ingenic-linux-kernel4.4.94-x2000_v12-v8.0-20220125/ingenic-linux-kernel4.4.94-x2000_v12-v8.0-20220125.tar.bz2> using FTP user `ingenic_public` and password `BFdg2f9B12`; Ingenic documents the credentials at <https://forum.ingenic.com/official-docs/id-802.html?utm_source=chatgpt.com>. See [source acquisition](docs/SOURCE-ACQUISITION.md) and [full build information](BUILD.md).

[Release notes](CHANGELOG.md) · [Package layout](docs/PACKAGE.md) · [Installation guide](docs/INSTALL.md) · [Configuration](docs/CONFIGURATION.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Uninstall](docs/UNINSTALL.md)

The installer refuses to overwrite an existing package-owned runtime. **This is not an in-place upgrade**: back up, stop and uninstall the old runtime before installing the new one. Preserve independent Wi-Fi management access while testing and upgrading.

### Features

- Locally built `mii.ko`, `usbnet.ko`, `asix.ko`, `cdc_ncm.ko` and `r8152.ko` modules for the qualified kernel.
- USB Ethernet primary-route handling with Wi-Fi fallback.
- DHCP startup with `udhcpc` and configurable adapter name through `USB_IFACE`.
- Configurable RX filtering: `drop_l2_8899=Y` by default, `rx_ipv4_only=N` by default. Strict filtering may block IPv6 and other L2 protocols; parameter changes are not persistent.
- SHA-256 verified release assets, deterministic archive generation and automatic checks against private network identifiers in the source bundle.

## About the v0.1.5 release

This branch is the v0.1.5 local build-tools lineage. The release archives bundle the locally built modules under `package/modules/` and provide an archive-root `install.sh` that is a full installer and installs the complete package. They do not bundle the SDK, kernel tree or cross-toolchain. See [full build information](BUILD.md).

The local build tools target `mii.ko`, `usbnet.ko`, `asix.ko`, `cdc_ncm.ko` and `r8152.ko`, so a locally built package can include `asix.ko` for USB ID `2001:3c05` and `r8152.ko` for USB ID `0bda:8153` when the supplied kernel tree declares those IDs and exposes `CONFIG_USB_NET_AX8817X` and `CONFIG_USB_RTL8152`.

The user reported successful printer tests with both locally built modules. The ASIX AX88772 USB Ethernet adapter registered and reached link up at 100 Mbps full duplex; the exact USB vendor/product ID was not captured. The RTL8153 adapter was logged as USB ID `0bda:8153` (`Product: USB 10/100/1000 LAN`), `r8152` v1.08.2 reached `carrier on`, and `ifconfig` showed `eth0` UP RUNNING at `192.168.23.88/24` with 55,135 RX packets, 77 TX packets and no errors.

A physical clean installation, deliberately induced overlay-full condition and forced boot-watchdog rollback were **not** qualified. The independent [AX88179B duplicate notification issue #1](https://github.com/Zaknin/Creality-K1C-ethernet-driver/issues/1) remains open.

## Installation

After installing the v0.1.5 package, set the interface name and create an `S46` boot hook. `/etc/init.d/usb_ethernet_primary` can be started manually, but init systems that run `/etc/init.d/S??*` scripts will not start it automatically until an `S46usb_ethernet_primary` name is present.

1. On the printer, edit the installed config:
   ```sh
   vi /usr/data/k1c-usb-ethernet-local/config.conf
   ```
   For the SSH workflow, the config is:
   ```sh
   vi /usr/data/k1c-usb-ethernet-local/runtime/config.conf
   ```
   Set:
   ```sh
   USB_IFACE=eth0
   KEEP_WIFI_FALLBACK=1
   ```

2. Create the automatic boot hook:
   ```sh
   rm -f /etc/init.d/S46usb_ethernet_primary.disabled
   ln -sf /etc/init.d/usb_ethernet_primary /etc/init.d/S46usb_ethernet_primary
   chmod 0755 /etc/init.d/usb_ethernet_primary
   sync
   reboot
   ```
   If symlinks are not supported, copy the script instead:
   ```sh
   cp /etc/init.d/usb_ethernet_primary /etc/init.d/S46usb_ethernet_primary
   chmod 0755 /etc/init.d/S46usb_ethernet_primary
   ```

3. After reboot, verify:
   ```sh
   ip addr show eth0
   cat /usr/data/k1c-usb-ethernet-local/primary-ethernet-boot.log
   ```

To disable automatic startup later, remove `/etc/init.d/S46usb_ethernet_primary`. Keep `/etc/init.d/usb_ethernet_primary` for manual `start`, `stop` and `restart`.

## Licensing and disclaimer

This is an independent, unofficial community project with no vendor affiliation. Historical build-tools scripts are licensed under the [MIT License](LICENSE); generated release archives include kernel-derived source/modules that retain applicable licensing obligations. See [DISCLAIMER.md](DISCLAIMER.md) and [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
