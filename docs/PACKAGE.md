# Package The Local Build

> **Scope:** This document describes the **v0.1.4 local build-tools**
> workflow in the `main` branch, **not** the prebuilt v1.0.5 release.
> Installation directories, startup scripts and runtime policies differ.
> For the current prebuilt release use the [current v1.0.5 runtime guide](LATEST-RUNTIME.md).
>
Run packaging on the Linux or WSL build machine after verification passes.

```sh
scripts/package-local-build.sh \
  --modules-dir output/modules \
  --out output/package
```

The script verifies the modules again, then creates:

```text
output/package/k1c-usb-ethernet-local.tar.gz
output/package/SHA256SUMS
```

## What The Package Contains

The archive contains:

- Your locally built `mii.ko`, `usbnet.ko`, `asix.ko`, `cdc_ncm.ko`, and `r8152.ko`.
- The printer runtime scripts from `runtime/`.
- `config.conf.example`.
- `module-hashes.sha256`.
- `package-manifest.txt`.
- A short `README.txt`.

This package is generated locally. Do not commit `output/` or `package-work/` to Git.

## Release Archives With Bundled Modules

The release TAR and ZIP use the same `package/` layout. Build them from a completed local build:

```sh
python3 tools/build-release-archives.py --modules-dir output/modules
```

Both archives contain:

```text
creality-k1c-ethernet-driver-v0.1.4/install.sh
creality-k1c-ethernet-driver-v0.1.4/package/modules/mii.ko
creality-k1c-ethernet-driver-v0.1.4/package/modules/usbnet.ko
creality-k1c-ethernet-driver-v0.1.4/package/modules/asix.ko
creality-k1c-ethernet-driver-v0.1.4/package/modules/cdc_ncm.ko
creality-k1c-ethernet-driver-v0.1.4/package/modules/r8152.ko
creality-k1c-ethernet-driver-v0.1.4/package/module-hashes.sha256
creality-k1c-ethernet-driver-v0.1.4/package/install.sh
creality-k1c-ethernet-driver-v0.1.4/package/S46usb_ethernet_primary
creality-k1c-ethernet-driver-v0.1.4/package/package-manifest.txt
creality-k1c-ethernet-driver-v0.1.4/package/SHA256SUMS
```

The archives also contain the source tree and runtime scripts. They do not include the SDK, kernel tree, cross-toolchain or private paths. See the [full build record](../BUILD.md).

## Install From A Release Archive

The generated root `install.sh` installs the whole release package by delegating to `package/install.sh`. The package installer follows the v1.0.5 safety model: it checks the Linux release, verifies `module-hashes.sha256` and `SHA256SUMS`, refuses to overwrite an existing destination, and does not enable boot unless asked:

```sh
cd creality-k1c-ethernet-driver-v0.1.4
sh install.sh
sh install.sh --enable-boot
```

`package/install.sh` also remains directly runnable from the `package/` directory. The default destination is `/usr/data/k1c-usb-ethernet-local`. Boot integration uses `/etc/init.d/usb_ethernet_primary` and is refused outside the default destination. This generated installer is distinct from the SSH workflow in [INSTALL.md](INSTALL.md).

## Check The Package Hash

From the repository root:

```sh
cat output/package/SHA256SUMS
sha256sum -c output/package/SHA256SUMS
```

The manifest uses the repository-relative path `output/package/k1c-usb-ethernet-local.tar.gz`, so run the check from the repository root.

Continue with [INSTALL.md](INSTALL.md).
