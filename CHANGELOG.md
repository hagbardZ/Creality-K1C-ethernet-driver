# Changelog

> This file tracks the **v0.x build-tools branch**, not the independently
> versioned v1.x prebuilt runtime line. For the latest runtime release
> see [v1.0.3](https://github.com/Zaknin/Creality-K1C-ethernet-driver/releases/tag/v1.0.3)
> and its [release history](https://github.com/Zaknin/Creality-K1C-ethernet-driver/blob/release/v1.0.3-rc1/docs/RELEASE-HISTORY.md).

## 0.1.5 - 2026-11-27

- Replaced the archive-root wrapper with a full v1.0.5-style installer that installs the generated `package/` payload directly.
- Kept the local-build defaults: `/usr/data/k1c-usb-ethernet-local` and `/etc/init.d/usb_ethernet_primary`.
- Kept `package/install.sh` directly runnable with the same kernel, checksum, destination and boot-hook safety checks.
- Updated release-archive documentation and tests for the full root installer.

## 0.1.4 - 2026-11-27

- Added an archive-root `install.sh` that installs the complete generated release package, matching the v1.0.5 archive entry point.
- Kept `package/install.sh` as the direct package installer used by the root wrapper.
- Updated release-archive documentation and tests for the root installer.

## 0.1.3 - 2026-11-27

- Added a v1.0.5-style installer to generated release archives with kernel, checksum, destination and boot-hook safety checks.
- Added an opt-in local-path boot hook template to generated release archives.
- Kept the SSH deploy workflow and local runtime installer unchanged.
- Updated release-archive documentation and tests for the new installer behavior.

## 0.1.2 - 2026-11-27

- Added a root `BUILD.md` with the complete local build record.
- Bundled all five locally built modules in the source TAR and ZIP payloads.
- Added deterministic release payload generation with module and package checksums.
- Added ASIX AX88772 link-up evidence supplied by the user; RTL8152 remains build-verified only.
- Excluded SDK, kernel, toolchain and private paths from release archives.
- Documented the Ingenic FTP kernel source URL, public credentials and Ingenic forum credentials reference.

## 0.1.1 - 2026-06-23

- Rewrote the documentation as a practical step-by-step guide.
- Added real filenames and copy-ready commands.
- Improved user-facing script help.
- Documented the known Ingenic X2000 Linux 4.4.94 package.
- Added the Baidu Pan folder and access code.
- Removed generated release archives from `main`.
- Removed generated release manifests from `main`.
- Removed unused empty fixture placeholders.
- Moved or removed maintainer-only documentation.
- Added cleanup and documentation regression tests.
- No prebuilt modules were added.
- No vendor source archive was added.
- No SDK or toolchain was added.
- No runtime networking behavior changed.

## 0.1.0 - 2026-06-23

- Initial unpublished scripts-only project.
- Added environment inspection, kernel-tree compatibility heuristics, build, verify, package, deploy, install, boot enable/disable, diagnostics, connectivity, and uninstall scripts.
- Added deterministic source archive tooling and release qualification tests.
- Added explicit no-binary, no-SDK, privacy, and provenance documentation.
